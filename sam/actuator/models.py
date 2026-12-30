"""Typed, immutable execution context and exception-free result contracts."""
from __future__ import annotations
import hashlib
import json
import re
import uuid
from dataclasses import dataclass
from datetime import datetime, timezone
from enum import Enum
from typing import Any, Generic, TypeVar

T = TypeVar("T")
_SHA_RE = re.compile(r"^(?:[0-9a-f]{40}|[0-9a-f]{64})$")
_BRANCH_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._/-]{0,249}$")

@dataclass(frozen=True, slots=True)
class PactResult(Generic[T]):
    ok: bool
    value: T | None = None
    code: str = ""
    details: str = ""

    @classmethod
    def success(cls, value: T) -> "PactResult[T]":
        return cls(ok=True, value=value)

    @classmethod
    def failure(cls, code: str, details: str) -> "PactResult[T]":
        return cls(ok=False, code=code, details=details)

class ClearanceLevel(str, Enum):
    UNTRUSTED = "UNTRUSTED"
    STANDARD = "STANDARD"
    RELEASE_SIGNER = "RELEASE_SIGNER"

@dataclass(frozen=True, slots=True)
class ExecutionContext:
    chain_id: str
    head_sha: str
    base_sha: str
    source_branch: str
    target_branch: str
    trigger_actor: str
    initiated_at: str
    spec_version: str
    clearance_level: ClearanceLevel
    context_digest: str

    def canonical_payload(self) -> dict[str, str]:
        return {
            "chain_id": self.chain_id, "head_sha": self.head_sha, "base_sha": self.base_sha,
            "source_branch": self.source_branch, "target_branch": self.target_branch,
            "trigger_actor": self.trigger_actor, "initiated_at": self.initiated_at,
            "spec_version": self.spec_version, "clearance_level": self.clearance_level.value,
        }

    def is_sealed(self) -> bool:
        encoded = json.dumps(self.canonical_payload(), sort_keys=True, separators=(",", ":")).encode("utf-8")
        return hashlib.sha256(encoded).hexdigest() == self.context_digest

    def verify_integrity(self) -> PactResult[bool]:
        if not self.is_sealed():
            return PactResult.failure("CONTEXT_INTEGRITY_MISMATCH", "Execution context digest does not match its immutable fields.")
        return PactResult.success(True)

def _branch_is_valid(value: Any) -> bool:
    if not isinstance(value, str) or not _BRANCH_RE.fullmatch(value):
        return False
    if value.endswith(("/", ".")) or ".." in value or "@{" in value:
        return False
    return not any(ord(char) < 32 or ord(char) == 127 for char in value)

def forge_execution_context(
    payload: Any, *, verified_signature: bool = False,
    actor_permissions: dict[str, Any] | None = None, now: datetime | None = None,
    spec_version: str = "1.0.0",
) -> PactResult[ExecutionContext]:
    """Build a sealed context. Unverified webhook data always receives UNTRUSTED clearance."""
    if not isinstance(payload, dict):
        return PactResult.failure("INVALID_WEBHOOK", "Webhook payload must be an object.")
    pull_request = payload.get("pull_request")
    if not isinstance(pull_request, dict):
        pull_request = payload
    head = pull_request.get("head")
    base = pull_request.get("base")
    head = head if isinstance(head, dict) else {}
    base = base if isinstance(base, dict) else {}
    head_sha = str(head.get("sha") or payload.get("head_sha") or "").lower()
    base_sha = str(base.get("sha") or payload.get("base_sha") or "").lower()
    source = head.get("ref") or payload.get("source_branch")
    target = base.get("ref") or payload.get("target_branch")
    sender = payload.get("sender")
    actor = sender.get("login") if isinstance(sender, dict) else payload.get("trigger_actor")
    if not _SHA_RE.fullmatch(head_sha) or not _SHA_RE.fullmatch(base_sha):
        return PactResult.failure("INVALID_COMMIT_REF", "Both head and base must be full 40- or 64-character hexadecimal commit IDs.")
    if not _branch_is_valid(source) or not _branch_is_valid(target):
        return PactResult.failure("INVALID_BRANCH_REF", "Source and target branch refs must be safe Git refs.")
    if not isinstance(actor, str) or not actor.strip() or len(actor) > 128:
        return PactResult.failure("INVALID_ACTOR", "A non-empty actor identity is required.")
    permissions = actor_permissions if isinstance(actor_permissions, dict) else {}
    if not verified_signature:
        clearance = ClearanceLevel.UNTRUSTED
    elif permissions.get("release_signer") is True:
        clearance = ClearanceLevel.RELEASE_SIGNER
    else:
        clearance = ClearanceLevel.STANDARD
    timestamp = now or datetime.now(timezone.utc)
    if timestamp.tzinfo is None:
        timestamp = timestamp.replace(tzinfo=timezone.utc)
    timestamp_text = timestamp.astimezone(timezone.utc).isoformat(timespec="microseconds").replace("+00:00", "Z")
    fields = {
        "chain_id": uuid.uuid4().hex, "head_sha": head_sha, "base_sha": base_sha,
        "source_branch": source, "target_branch": target, "trigger_actor": actor.strip(),
        "initiated_at": timestamp_text, "spec_version": spec_version, "clearance_level": clearance.value,
    }
    digest = hashlib.sha256(json.dumps(fields, sort_keys=True, separators=(",", ":")).encode("utf-8")).hexdigest()
    return PactResult.success(ExecutionContext(
        chain_id=fields["chain_id"], head_sha=head_sha, base_sha=base_sha,
        source_branch=source, target_branch=target, trigger_actor=actor.strip(),
        initiated_at=timestamp_text, spec_version=spec_version,
        clearance_level=clearance, context_digest=digest,
    ))
