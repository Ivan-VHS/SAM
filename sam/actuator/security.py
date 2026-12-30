"""Artifact integrity chain using standard-library HMAC-SHA256.

The signing key is supplied by the host environment and is never persisted in the
repository or seal metadata. This is keyed integrity, not an Ed25519 public-key
signature; see docs/GITHUB_ACTUATOR_CORE_V1.md.
"""
from __future__ import annotations
import hashlib
import hmac
import json
import os
import tempfile
from pathlib import Path
from typing import Any
from .models import ClearanceLevel, ExecutionContext, PactResult

SEAL_SCHEMA = "sam.actuator.artifact-seal.v1"

def _key_bytes(signing_key: bytes | str | None) -> bytes | None:
    if signing_key is None:
        value = os.environ.get("SAM_ACTUATOR_SIGNING_KEY")
        if not value:
            return None
        key = value.encode("utf-8")
    else:
        key = signing_key.encode("utf-8") if isinstance(signing_key, str) else signing_key
    return key if isinstance(key, bytes) and len(key) >= 32 else None

def _canonical(value: dict[str, Any]) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")

def _file_digest(path: Path) -> tuple[str, int]:
    digest = hashlib.sha256()
    size = 0
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
            size += len(chunk)
    return digest.hexdigest(), size

def _write_private_atomic(path: Path, content: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    descriptor, temporary = tempfile.mkstemp(prefix=".sam-seal-", dir=path.parent)
    try:
        if hasattr(os, "fchmod"):
            os.fchmod(descriptor, 0o600)
        with os.fdopen(descriptor, "wb") as stream:
            stream.write(content)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, path)
    except Exception:
        try:
            os.unlink(temporary)
        except OSError:
            pass
        raise

def seal_artifact_chain(
    artifact_path: str | Path, context: ExecutionContext, *,
    signing_key: bytes | str | None = None,
) -> PactResult[dict[str, Any]]:
    path = Path(artifact_path)
    key = _key_bytes(signing_key)
    if key is None:
        return PactResult.failure("SIGNING_KEY_UNAVAILABLE", "Set SAM_ACTUATOR_SIGNING_KEY to at least 32 bytes; no fallback key is generated.")
    if context.clearance_level is ClearanceLevel.UNTRUSTED or not context.is_sealed():
        return PactResult.failure("CONTEXT_NOT_AUTHORIZED", "A verified, sealed execution context is required.")
    if not path.is_file() or path.is_symlink():
        return PactResult.failure("ARTIFACT_NOT_REGULAR_FILE", "Artifact must be an existing regular file, not a symlink.")
    try:
        digest, size = _file_digest(path)
        envelope: dict[str, Any] = {
            "schema": SEAL_SCHEMA, "algorithm": "HMAC-SHA256",
            "artifact": {"name": path.name, "sha256": digest, "size": size},
            "chain": {"id": context.chain_id, "context_digest": context.context_digest},
        }
        envelope["signature"] = hmac.new(key, _canonical(envelope), hashlib.sha256).hexdigest()
        sidecar = Path(str(path) + ".seal.json")
        _write_private_atomic(sidecar, _canonical(envelope) + b"\n")
        return PactResult.success({"seal_path": str(sidecar), **envelope})
    except OSError as exc:
        return PactResult.failure("SEAL_WRITE_FAILED", str(exc))

def verify_artifact_seal(
    artifact_path: str | Path, *, signing_key: bytes | str | None = None,
    expected_chain_id: str | None = None,
) -> PactResult[dict[str, Any]]:
    path = Path(artifact_path)
    sidecar = Path(str(path) + ".seal.json")
    key = _key_bytes(signing_key)
    if key is None:
        return PactResult.failure("SIGNING_KEY_UNAVAILABLE", "A 32-byte signing key is required to verify the seal.")
    try:
        envelope = json.loads(sidecar.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        return PactResult.failure("SEAL_UNREADABLE", str(exc))
    if not isinstance(envelope, dict) or envelope.get("schema") != SEAL_SCHEMA:
        return PactResult.failure("SEAL_SCHEMA_INVALID", "Artifact seal schema is unsupported.")
    signature = envelope.get("signature")
    if not isinstance(signature, str):
        return PactResult.failure("SEAL_SIGNATURE_MISSING", "Artifact seal has no signature.")
    unsigned = dict(envelope)
    unsigned.pop("signature", None)
    expected = hmac.new(key, _canonical(unsigned), hashlib.sha256).hexdigest()
    if not hmac.compare_digest(signature, expected):
        return PactResult.failure("SEAL_SIGNATURE_INVALID", "Artifact seal signature does not match.")
    chain = envelope.get("chain", {})
    artifact = envelope.get("artifact", {})
    if expected_chain_id and chain.get("id") != expected_chain_id:
        return PactResult.failure("CHAIN_ID_MISMATCH", "Artifact belongs to a different execution chain.")
    if not path.is_file() or path.is_symlink():
        return PactResult.failure("ARTIFACT_NOT_REGULAR_FILE", "Artifact is missing or is not a regular file.")
    try:
        digest, size = _file_digest(path)
    except OSError as exc:
        return PactResult.failure("ARTIFACT_READ_FAILED", str(exc))
    if digest != artifact.get("sha256") or size != artifact.get("size"):
        return PactResult.failure("ARTIFACT_CONTENT_MISMATCH", "Artifact bytes or size differ from the sealed content.")
    return PactResult.success({"verified": True, "chain_id": chain.get("id"), "sha256": digest, "size": size})
