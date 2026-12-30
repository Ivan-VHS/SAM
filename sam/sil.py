"""SIL: the small, deterministic integration language used by SAM.

SIL is declarative. It cannot execute commands, load plugins, interpolate
variables, or carry credentials. Its output is a normalized JSON registry.
"""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path
from typing import Any

SCHEMA = "sam.integration-registry.v1"
HEADER = "sil 1"
_ALLOWED_ADAPTERS = {"github-cli", "reaper-runtime", "sam-local"}
_REQUIRED_FIELDS = {
    "adapter", "direction", "contract", "capabilities", "idempotency",
    "timeout_ms", "requires_confirmation",
}
_FORBIDDEN_FIELDS = {
    "command", "shell", "run", "exec", "script", "environment",
    "env", "token", "secret", "credential", "interpolate",
}
_ID_RE = re.compile(r"^[a-z][a-z0-9-]{1,47}$")
_FIELD_RE = re.compile(r"^([a-z][a-z0-9_]*)\s*=\s*(.+)$")
_BLOCK_RE = re.compile(r"^integration\s+([a-z][a-z0-9-]{1,47})\s*\{$")
_BARE_RE = re.compile(r"^[A-Za-z][A-Za-z0-9_.:-]*$")
_INTEGER_RE = re.compile(r"^-?(0|[1-9][0-9]*)$")


class SilError(ValueError):
    """An actionable SIL syntax or contract error."""


def _reject_symlink_components(base: Path, relative: Path, context: str) -> None:
    cursor = base
    for part in relative.parts:
        cursor = cursor / part
        if cursor.is_symlink():
            raise SilError(f"{context}: symlink path components are not allowed: {relative}")


def _strip_comment(line: str) -> str:
    quoted = False
    escaped = False
    for index, char in enumerate(line):
        if escaped:
            escaped = False
            continue
        if char == "\\" and quoted:
            escaped = True
            continue
        if char == '"':
            quoted = not quoted
        elif char == "#" and not quoted:
            return line[:index]
    return line


def _parse_value(raw: str, line_number: int) -> Any:
    value = raw.strip()
    if not value:
        raise SilError(f"line {line_number}: missing value")
    if value.startswith(('"', "[", "{")):
        try:
            return json.loads(value)
        except json.JSONDecodeError as exc:
            raise SilError(
                f"line {line_number}: invalid JSON value at column {exc.colno}: {exc.msg}"
            ) from exc
    if value in {"true", "false"}:
        return value == "true"
    if _INTEGER_RE.fullmatch(value):
        return int(value)
    if _BARE_RE.fullmatch(value):
        return value
    raise SilError(
        f"line {line_number}: use a quoted string, JSON array, boolean, integer, or bare identifier"
    )


def parse(source: str) -> list[dict[str, Any]]:
    """Parse SIL 1 source into integration declarations."""
    if not isinstance(source, str):
        raise SilError("source must be text")
    declarations: list[dict[str, Any]] = []
    current: dict[str, Any] | None = None
    header_seen = False
    for line_number, original in enumerate(source.splitlines(), start=1):
        line = _strip_comment(original).strip()
        if not line:
            continue
        if not header_seen:
            if line != HEADER:
                raise SilError(f"line {line_number}: expected '{HEADER}'")
            header_seen = True
            continue
        if current is None:
            match = _BLOCK_RE.fullmatch(line)
            if not match:
                raise SilError(f"line {line_number}: expected 'integration <id> {{'")
            integration_id = match.group(1)
            if integration_id in {item["id"] for item in declarations}:
                raise SilError(f"line {line_number}: duplicate integration id '{integration_id}'")
            current = {"id": integration_id}
            continue
        if line == "}":
            declarations.append(current)
            current = None
            continue
        if "{" in line or "}" in line:
            raise SilError(f"line {line_number}: nested blocks are not supported")
        match = _FIELD_RE.fullmatch(line)
        if not match:
            raise SilError(f"line {line_number}: expected 'field = value' or '}}'")
        key, raw_value = match.groups()
        if key in _FORBIDDEN_FIELDS:
            raise SilError(f"line {line_number}: field '{key}' is forbidden in declarative SIL")
        if key in current:
            raise SilError(f"line {line_number}: duplicate field '{key}'")
        current[key] = _parse_value(raw_value, line_number)
    if not header_seen:
        raise SilError("missing SIL header 'sil 1'")
    if current is not None:
        raise SilError(f"integration '{current['id']}' is missing closing '}}'")
    if not declarations:
        raise SilError("SIL source must declare at least one integration")
    return declarations


def _resolve_contract(root: Path, raw_path: str, integration_id: str) -> Path:
    relative = Path(raw_path)
    if relative.is_absolute() or ".." in relative.parts or not relative.parts:
        raise SilError(f"integration '{integration_id}': contract path must stay inside the repository")
    base = root.resolve()
    _reject_symlink_components(base, relative, f"integration '{integration_id}'")
    candidate = (base / relative).resolve()
    try:
        candidate.relative_to(base)
    except ValueError as exc:
        raise SilError(f"integration '{integration_id}': contract path escapes the repository") from exc
    if not candidate.is_file():
        raise SilError(f"integration '{integration_id}': contract file does not exist: {raw_path}")
    return candidate


def validate_declarations(declarations: list[dict[str, Any]], root: Path) -> list[dict[str, Any]]:
    """Validate types, capabilities, safety constraints and contract paths."""
    normalized: list[dict[str, Any]] = []
    base = root.resolve()
    for item in declarations:
        if not isinstance(item, dict) or not isinstance(item.get("id"), str):
            raise SilError("each integration declaration must have a text id")
        integration_id = item["id"]
        if not _ID_RE.fullmatch(integration_id):
            raise SilError(f"invalid integration id: {integration_id!r}")
        missing = sorted(_REQUIRED_FIELDS - item.keys())
        unknown = sorted(item.keys() - (_REQUIRED_FIELDS | {"id", "description"}))
        if missing:
            raise SilError(f"integration '{integration_id}': missing fields: {', '.join(missing)}")
        if unknown:
            raise SilError(f"integration '{integration_id}': unknown fields: {', '.join(unknown)}")
        adapter = item["adapter"]
        if not isinstance(adapter, str) or adapter not in _ALLOWED_ADAPTERS:
            raise SilError(f"integration '{integration_id}': unsupported adapter '{adapter}'")
        direction = item["direction"]
        if not isinstance(direction, str) or direction not in {"read", "write"}:
            raise SilError(f"integration '{integration_id}': direction must be read or write")
        if not isinstance(item["contract"], str) or not item["contract"].strip():
            raise SilError(f"integration '{integration_id}': contract must be a relative path")
        contract_path = _resolve_contract(base, item["contract"], integration_id)
        capabilities = item["capabilities"]
        if (
            not isinstance(capabilities, list)
            or not capabilities
            or any(not isinstance(value, str) or not value.strip() for value in capabilities)
            or len(set(capabilities)) != len(capabilities)
        ):
            raise SilError(f"integration '{integration_id}': capabilities must be a non-empty unique string array")
        for capability in capabilities:
            if not re.fullmatch(r"[a-z][a-z0-9_-]*:[a-z][a-z0-9_-]*", capability):
                raise SilError(f"integration '{integration_id}': invalid capability '{capability}'")
        idempotency = item["idempotency"]
        if not isinstance(idempotency, str) or idempotency not in {"required", "not_applicable"}:
            raise SilError(f"integration '{integration_id}': idempotency must be required or not_applicable")
        timeout_ms = item["timeout_ms"]
        if isinstance(timeout_ms, bool) or not isinstance(timeout_ms, int) or not 1 <= timeout_ms <= 60000:
            raise SilError(f"integration '{integration_id}': timeout_ms must be an integer from 1 to 60000")
        confirmation = item["requires_confirmation"]
        if not isinstance(confirmation, bool):
            raise SilError(f"integration '{integration_id}': requires_confirmation must be boolean")
        if direction == "write" and (idempotency != "required" or confirmation is not True):
            raise SilError(f"integration '{integration_id}': write access requires idempotency and explicit confirmation")
        description = item.get("description", "")
        if not isinstance(description, str):
            raise SilError(f"integration '{integration_id}': description must be text")
        normalized.append({
            "id": integration_id, "adapter": adapter, "direction": direction,
            "contract": item["contract"],
            "contract_sha256": hashlib.sha256(contract_path.read_bytes()).hexdigest(),
            "capabilities": list(capabilities), "idempotency": idempotency,
            "timeout_ms": timeout_ms, "requires_confirmation": confirmation,
            "description": description,
        })
    return normalized


def validate_file(path: Path, root: Path) -> list[dict[str, Any]]:
    try:
        source = path.read_text(encoding="utf-8")
    except (OSError, UnicodeError) as exc:
        raise SilError(f"cannot read SIL source {path}: {exc}") from exc
    return validate_declarations(parse(source), root)


def compile_file(path: Path, root: Path) -> dict[str, Any]:
    """Compile SIL to a stable, JSON-serializable integration registry."""
    base = root.resolve()
    relative_source = path if not path.is_absolute() else path.relative_to(base) if path.is_relative_to(base) else path
    if relative_source.is_absolute() or ".." in relative_source.parts:
        raise SilError("SIL source must be inside the repository")
    _reject_symlink_components(base, relative_source, "SIL source")
    normalized_path = (base / relative_source).resolve()
    try:
        source_name = normalized_path.relative_to(base).as_posix()
    except ValueError as exc:
        raise SilError("SIL source must be inside the repository") from exc
    source = normalized_path.read_text(encoding="utf-8")
    integrations = validate_declarations(parse(source), base)
    return {
        "schema": SCHEMA,
        "language": {"name": "SAM Integration Language", "version": 1},
        "source": source_name,
        "source_sha256": hashlib.sha256(source.encode("utf-8")).hexdigest(),
        "integrations": integrations,
    }
