"""Guarded local administration of SAM-owned checks, CLI entries and artifacts."""
from __future__ import annotations

import json
import os
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

REGISTRY_RELATIVE = Path("contracts/managed_ops.v1.json")
CLEANUP_ROOTS = (Path(".sam-cache"), Path(".sam-generated"), Path(".sam-logs"))
CLEANUP_CONFIRMATION = "CLEAN-SAM"


class AdminError(ValueError):
    """An actionable SAM administration error."""


def _registry_path(root: Path) -> Path:
    base = root.resolve()
    lexical = base / REGISTRY_RELATIVE
    cursor = base
    for part in REGISTRY_RELATIVE.parts:
        cursor = cursor / part
        if cursor.is_symlink():
            raise AdminError("managed operations registry path cannot contain symlinks")
    path = lexical.resolve()
    try:
        path.relative_to(base)
    except ValueError as exc:
        raise AdminError("managed operations registry escapes repository") from exc
    if not path.is_file():
        raise AdminError(f"managed operations registry is missing: {REGISTRY_RELATIVE}")
    return path


def load_registry(root: Path) -> dict[str, Any]:
    path = _registry_path(root)
    try:
        registry = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise AdminError(f"cannot read managed operations registry: {exc}") from exc
    if not isinstance(registry, dict) or registry.get("schema") != "sam.managed-operations.v1":
        raise AdminError("managed operations registry has an unsupported schema")
    return registry


def validate_registry(root: Path) -> dict[str, Any]:
    registry = load_registry(root)
    errors: list[str] = []
    base = root.resolve()
    for collection, path_field in (("checks", "workflow"), ("cli_tools", "entry")):
        entries = registry.get(collection)
        if not isinstance(entries, list):
            errors.append(f"{collection} must be an array")
            continue
        seen: set[str] = set()
        for index, entry in enumerate(entries):
            label = f"{collection}[{index}]"
            if not isinstance(entry, dict):
                errors.append(f"{label} must be an object")
                continue
            identifier = entry.get("id")
            if not isinstance(identifier, str) or not identifier:
                errors.append(f"{label}.id must be non-empty text")
            elif identifier in seen:
                errors.append(f"{collection} contains duplicate id '{identifier}'")
            else:
                seen.add(identifier)
            state = entry.get("state")
            if not isinstance(state, str) or state not in {"active", "retired", "external"}:
                errors.append(f"{label}.state must be active, retired or external")
            if state == "retired":
                if not isinstance(entry.get("retired_reason"), str) or not entry["retired_reason"].strip():
                    errors.append(f"{label} retired entry requires retired_reason")
                if not isinstance(entry.get("retired_at"), str) or not entry["retired_at"].strip():
                    errors.append(f"{label} retired entry requires retired_at")
            reference = entry.get(path_field)
            if not isinstance(reference, str) or not reference:
                errors.append(f"{label}.{path_field} must be non-empty text")
            elif collection == "cli_tools" and reference.startswith("external:"):
                if state != "external":
                    errors.append(f"{label}: external CLI reference must have state 'external'")
            else:
                relative = Path(reference)
                if relative.is_absolute() or ".." in relative.parts:
                    errors.append(f"{label}.{path_field} must remain inside the repository")
                    continue
                cursor = base
                unsafe_link = False
                for part in relative.parts:
                    cursor = cursor / part
                    if cursor.is_symlink():
                        unsafe_link = True
                        break
                if unsafe_link:
                    errors.append(f"{label}.{path_field} cannot contain symlink components")
                    continue
                candidate = (base / relative).resolve()
                try:
                    candidate.relative_to(base)
                except ValueError:
                    errors.append(f"{label}.{path_field} escapes the repository")
                    continue
                if not candidate.is_file():
                    errors.append(f"{label}.{path_field} does not identify a repository file")
    history = registry.get("audit_log", [])
    if not isinstance(history, list) or any(not isinstance(item, dict) for item in history):
        errors.append("audit_log must be an array of objects")
    return {
        "valid": not errors,
        "errors": errors,
        "checks": len(registry.get("checks", [])) if isinstance(registry.get("checks"), list) else 0,
        "cli_tools": len(registry.get("cli_tools", [])) if isinstance(registry.get("cli_tools"), list) else 0,
        "audit_events": len(history) if isinstance(history, list) else 0,
    }


def list_resources(root: Path, collection: str) -> list[dict[str, Any]]:
    if collection not in {"checks", "cli_tools"}:
        raise AdminError("collection must be checks or cli_tools")
    registry = load_registry(root)
    entries = registry.get(collection)
    if not isinstance(entries, list):
        raise AdminError(f"registry field '{collection}' must be an array")
    return entries


def _write_registry(root: Path, registry: dict[str, Any]) -> None:
    path = _registry_path(root)
    parent = path.parent
    if parent.is_symlink():
        raise AdminError("managed operations registry directory cannot be a symlink")
    payload = json.dumps(registry, ensure_ascii=False, indent=2) + "\n"
    fd, temp_name = tempfile.mkstemp(prefix="managed-ops-", suffix=".tmp", dir=str(parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as stream:
            stream.write(payload)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temp_name, path)
    except Exception:
        try:
            os.unlink(temp_name)
        except OSError:
            pass
        raise


def retire_resource(
    root: Path,
    collection: str,
    identifier: str,
    reason: str,
    *,
    apply: bool = False,
    confirmation: str | None = None,
) -> dict[str, Any]:
    if collection not in {"checks", "cli_tools"}:
        raise AdminError("collection must be checks or cli_tools")
    if not isinstance(identifier, str) or not identifier or len(identifier) > 80:
        raise AdminError("a valid resource id is required")
    if not isinstance(reason, str) or not 8 <= len(reason.strip()) <= 240:
        raise AdminError("reason must contain 8 to 240 non-whitespace characters")
    registry = load_registry(root)
    entries = registry.get(collection)
    if not isinstance(entries, list):
        raise AdminError(f"registry field '{collection}' must be an array")
    match = next((entry for entry in entries if isinstance(entry, dict) and entry.get("id") == identifier), None)
    if match is None:
        raise AdminError(f"unknown {collection} id: {identifier}")
    if match.get("state") == "external":
        raise AdminError("external tools and GitHub-hosted checks cannot be retired by SAM")
    if match.get("state") == "retired":
        return {"changed": False, "state": "retired", "id": identifier, "message": "already retired"}
    if not apply:
        return {
            "changed": False, "state": "active", "id": identifier,
            "message": "dry-run: would retire this SAM-owned registry entry only",
        }
    if confirmation != identifier:
        raise AdminError(f"apply requires --confirm {identifier}")
    recorded_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
    match["state"] = "retired"
    match["retired_reason"] = reason.strip()
    match["retired_at"] = recorded_at
    history = registry.setdefault("audit_log", [])
    if not isinstance(history, list):
        raise AdminError("audit_log must be an array before a change can be recorded")
    history.append({
        "action": "retire", "collection": collection, "id": identifier,
        "reason": reason.strip(), "recorded_at": recorded_at,
    })
    _write_registry(root, registry)
    return {"changed": True, "state": "retired", "id": identifier, "recorded_at": recorded_at}


def cleanup_candidates(root: Path) -> tuple[list[Path], list[str]]:
    base = root.resolve()
    files: list[Path] = []
    skipped: list[str] = []
    for relative in CLEANUP_ROOTS:
        candidate_root = base / relative
        if not candidate_root.exists() and not candidate_root.is_symlink():
            continue
        if candidate_root.is_symlink() or not candidate_root.is_dir():
            skipped.append(f"{relative}: not a regular directory; skipped")
            continue
        for current, directory_names, file_names in os.walk(candidate_root, topdown=True, followlinks=False):
            current_path = Path(current)
            safe_dirs: list[str] = []
            for name in directory_names:
                child = current_path / name
                if child.is_symlink():
                    skipped.append(f"{child.relative_to(base)}: symlink directory; skipped")
                else:
                    safe_dirs.append(name)
            directory_names[:] = safe_dirs
            for name in file_names:
                child = current_path / name
                if child.is_symlink() or not child.is_file():
                    skipped.append(f"{child.relative_to(base)}: non-regular file; skipped")
                    continue
                resolved = child.resolve()
                try:
                    resolved.relative_to(base)
                except ValueError:
                    skipped.append(f"{child}: resolved outside repository; skipped")
                    continue
                files.append(child)
    return sorted(files), skipped


def cleanup_generated(
    root: Path,
    *,
    apply: bool = False,
    confirmation: str | None = None,
) -> dict[str, Any]:
    candidates, skipped = cleanup_candidates(root)
    if not apply:
        return {
            "applied": False, "candidate_count": len(candidates),
            "candidates": [path.relative_to(root.resolve()).as_posix() for path in candidates],
            "skipped": skipped, "message": "dry-run only; no files were removed",
        }
    if confirmation != CLEANUP_CONFIRMATION:
        raise AdminError(f"apply requires --confirm {CLEANUP_CONFIRMATION}")
    base = root.resolve()
    removed: list[str] = []
    allowed_roots = {part.as_posix() for part in CLEANUP_ROOTS}
    for path in candidates:
        resolved = path.resolve()
        if path.is_symlink() or not path.is_file():
            skipped.append(f"{path}: changed during cleanup; skipped")
            continue
        try:
            relative = resolved.relative_to(base)
        except ValueError:
            skipped.append(f"{path}: changed to resolve outside repository; skipped")
            continue
        if not relative.parts or relative.parts[0] not in allowed_roots:
            skipped.append(f"{path}: outside cleanup allow-list; skipped")
            continue
        path.unlink()
        removed.append(relative.as_posix())
    for relative in CLEANUP_ROOTS:
        directory = base / relative
        if directory.is_dir() and not directory.is_symlink():
            for current, directory_names, _ in os.walk(directory, topdown=False, followlinks=False):
                current_path = Path(current)
                if current_path.is_symlink():
                    continue
                for name in directory_names:
                    child = current_path / name
                    if child.is_dir() and not child.is_symlink():
                        try:
                            child.rmdir()
                        except OSError:
                            pass
            try:
                directory.rmdir()
            except OSError:
                pass
    return {"applied": True, "removed_count": len(removed), "removed": removed, "skipped": skipped}
