#!/usr/bin/env python3
"""Validate the repository's monolithic system-core graph without third-party packages."""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

MANIFEST = Path(".architecture/system-core.v1.json")
SCHEMA = Path(".architecture/system-core.v1.schema.json")
MODULE_ID = re.compile(r"^[a-z][a-z0-9-]*$")


def _read_json(path: Path, errors: list[str]) -> dict[str, Any] | None:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        errors.append(f"{path.as_posix()}: cannot read valid UTF-8 JSON ({exc})")
        return None
    if not isinstance(value, dict):
        errors.append(f"{path.as_posix()}: root must be an object")
        return None
    return value


def _safe_file(root: Path, raw_path: Any, label: str, errors: list[str]) -> None:
    if not isinstance(raw_path, str) or not raw_path:
        errors.append(f"{label}: path must be a non-empty string")
        return
    candidate = Path(raw_path)
    if candidate.is_absolute() or ".." in candidate.parts:
        errors.append(f"{label}: path escapes repository root: {raw_path}")
        return
    if not (root / candidate).is_file():
        errors.append(f"{label}: referenced file does not exist: {raw_path}")


def _check_graph(modules: list[dict[str, Any]], errors: list[str]) -> None:
    by_id = {module["id"]: module for module in modules if isinstance(module, dict) and isinstance(module.get("id"), str)}
    visiting: set[str] = set()
    visited: set[str] = set()

    def visit(module_id: str) -> None:
        if module_id in visited:
            return
        if module_id in visiting:
            errors.append(f"dependency cycle reaches module: {module_id}")
            return
        visiting.add(module_id)
        for dependency in by_id[module_id].get("depends", []):
            if dependency in by_id:
                visit(dependency)
        visiting.remove(module_id)
        visited.add(module_id)

    for module_id in by_id:
        visit(module_id)


def validate(root: Path) -> list[str]:
    errors: list[str] = []
    root = root.resolve()
    manifest = _read_json(root / MANIFEST, errors)
    schema = _read_json(root / SCHEMA, errors)
    if manifest is None or schema is None:
        return errors

    if schema.get("$id") != "https://schemas.ivan-vhs.dev/ivhs.system-core.v1.schema.json":
        errors.append(f"{SCHEMA.as_posix()}: unexpected schema identity")
    if manifest.get("schema") != "ivhs.system-core.v1":
        errors.append(f"{MANIFEST.as_posix()}: unsupported schema")
    for field in ("repository", "product", "domain", "runtime"):
        if not isinstance(manifest.get(field), str) or not manifest[field].strip():
            errors.append(f"{MANIFEST.as_posix()}: {field} must be a non-empty string")

    architecture = manifest.get("architecture")
    if not isinstance(architecture, dict):
        errors.append("architecture must be an object")
        return errors
    modules = architecture.get("modules")
    if not isinstance(modules, list) or len(modules) < 2:
        errors.append("architecture.modules must contain at least two modules")
        return errors

    ids: list[str] = []
    by_id: dict[str, dict[str, Any]] = {}
    for index, module in enumerate(modules):
        label = f"architecture.modules[{index}]"
        if not isinstance(module, dict):
            errors.append(f"{label}: module must be an object")
            continue
        module_id = module.get("id")
        if not isinstance(module_id, str) or not MODULE_ID.fullmatch(module_id):
            errors.append(f"{label}: invalid module id")
            continue
        ids.append(module_id)
        by_id[module_id] = module
        for field in ("kind", "owns"):
            if not isinstance(module.get(field), str) or not module[field].strip():
                errors.append(f"{label}: {field} must be a non-empty string")
        if module.get("maturity") not in {"implemented", "partial", "specified", "planned"}:
            errors.append(f"{label}: unsupported maturity")
        for field in ("sources", "tests", "depends"):
            value = module.get(field)
            if not isinstance(value, list):
                errors.append(f"{label}: {field} must be an array")
                continue
            if field in {"sources", "tests"} and not value:
                errors.append(f"{label}: {field} must not be empty")
            if len(value) != len(set(value)):
                errors.append(f"{label}: {field} contains duplicates")
            if field in {"sources", "tests"}:
                for path in value:
                    _safe_file(root, path, label, errors)

    if len(ids) != len(set(ids)):
        errors.append("module ids must be unique")

    known = set(ids)
    for module_id, module in by_id.items():
        dependencies = module.get("depends", [])
        if not isinstance(dependencies, list):
            continue
        for dependency in dependencies:
            if dependency not in known:
                errors.append(f"{module_id}: unknown dependency {dependency}")
            if dependency == module_id:
                errors.append(f"{module_id}: self-dependency is forbidden")
    _check_graph(modules, errors)

    entrypoint = architecture.get("entrypoint")
    if entrypoint not in by_id or by_id.get(entrypoint, {}).get("kind") != "composition":
        errors.append("architecture.entrypoint must reference the composition module")
    composition = by_id.get(entrypoint, {})
    reachable: set[str] = set()

    def collect(module_id: str) -> None:
        for dependency in by_id.get(module_id, {}).get("depends", []):
            if dependency in by_id and dependency not in reachable:
                reachable.add(dependency)
                collect(dependency)

    if entrypoint in by_id:
        collect(entrypoint)
        missing_from_root = known - {entrypoint} - reachable
        if missing_from_root:
            errors.append("composition root does not reach modules: " + ", ".join(sorted(missing_from_root)))

    lifecycle = architecture.get("lifecycle")
    if not isinstance(lifecycle, dict):
        errors.append("architecture.lifecycle must be an object")
    else:
        states = lifecycle.get("states")
        transitions = lifecycle.get("transitions")
        if not isinstance(states, list) or len(states) != len(set(states)):
            errors.append("lifecycle.states must be a unique array")
            states = []
        state_set = set(states)
        if lifecycle.get("initial") not in state_set:
            errors.append("lifecycle.initial must be a declared state")
        if not isinstance(transitions, dict):
            errors.append("lifecycle.transitions must be an object")
        else:
            for source, destinations in transitions.items():
                if source not in state_set or not isinstance(destinations, list):
                    errors.append(f"invalid lifecycle transition source: {source}")
                    continue
                for destination in destinations:
                    if destination not in state_set:
                        errors.append(f"unknown lifecycle destination: {destination}")

    for field in ("invariants", "boundaries"):
        values = manifest.get(field)
        if not isinstance(values, list) or len(values) < (3 if field == "invariants" else 2):
            errors.append(f"{field} must contain the required architectural statements")
        elif any(not isinstance(value, str) or len(value.strip()) < 12 for value in values):
            errors.append(f"{field} contains an empty or underspecified statement")
        elif len(values) != len(set(values)):
            errors.append(f"{field} contains duplicate statements")

    migration = manifest.get("migration")
    if not isinstance(migration, dict) or not isinstance(migration.get("supersedes"), list) or not isinstance(migration.get("policy"), str):
        errors.append("migration must identify superseded registers and the new source-of-truth policy")
    verification = manifest.get("verification")
    if not isinstance(verification, dict) or verification.get("validator") != "tools/validate_system_core.py":
        errors.append("verification must point to the canonical validator")

    return errors


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate the system-core dependency graph and evidence paths.")
    parser.add_argument("--root", type=Path, default=Path.cwd(), help="repository root (default: current directory)")
    args = parser.parse_args()
    errors = validate(args.root)
    if errors:
        for error in errors:
            print(f"ERROR: {error}", file=sys.stderr)
        return 1
    manifest_path = args.root / MANIFEST
    data = json.loads(manifest_path.read_text(encoding="utf-8"))
    modules = data["architecture"]["modules"]
    print(f"system-core valid: {data['repository']} — {len(modules)} modules, acyclic graph, source/test evidence present")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
