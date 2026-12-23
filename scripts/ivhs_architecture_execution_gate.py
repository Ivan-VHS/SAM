#!/usr/bin/env python3
"""Cross-repository execution gate for the IVHS modular-monolith contract.

The gate is intentionally read-only: it inventories declared architecture,
checks structural invariants, and reports migration evidence without deleting
compatibility code or rewriting product build systems.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
from collections import defaultdict
from pathlib import Path
from typing import Any, Iterable

BINDING_PATH = Path(".architecture/monolith-binding.v1.json")
INVENTORY_CANDIDATES = (
    Path(".architecture/module-boundaries.v1.json"),
    Path(".vhs/repository-architecture.v1.json"),
)
SKIP_DIRS = {".git", ".venv", "venv", "node_modules", "build", "dist", "target", "vendor"}
BUILD_MARKERS = (
    "CMakeLists.txt", "Makefile", "pyproject.toml", "Cargo.toml",
    "go.mod", "package.json", "mkdocs.yml", "requirements.txt",
)


def read_json(path: Path) -> tuple[dict[str, Any] | None, str | None]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return None, f"missing {path.as_posix()}"
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        return None, f"cannot read {path.as_posix()}: {exc}"
    if not isinstance(value, dict):
        return None, f"{path.as_posix()} must contain a JSON object"
    return value, None


def _strings(value: Any) -> list[str]:
    if isinstance(value, str):
        return [value]
    if isinstance(value, list):
        return [item for item in value if isinstance(item, str)]
    return []


def _module_entries(document: dict[str, Any]) -> list[dict[str, Any]]:
    for key in ("modules", "layers"):
        values = document.get(key)
        if isinstance(values, list):
            return [item for item in values if isinstance(item, dict)]
    return []


def find_dependency_cycles(entries: Iterable[dict[str, Any]]) -> list[list[str]]:
    modules = list(entries)
    identifiers = [
        item.get("id") for item in modules
        if isinstance(item.get("id"), str) and item.get("id")
    ]
    known = set(identifiers)
    graph: dict[str, list[str]] = {item: [] for item in known}
    for module in modules:
        identifier = module.get("id")
        if identifier not in known:
            continue
        for dependency in _strings(module.get("depends_on")):
            if dependency in known:
                graph[identifier].append(dependency)

    state: dict[str, int] = {}
    stack: list[str] = []
    cycles: list[list[str]] = []

    def visit(node: str) -> None:
        state[node] = 1
        stack.append(node)
        for dependency in graph[node]:
            if state.get(dependency, 0) == 0:
                visit(dependency)
            elif state.get(dependency) == 1:
                start = stack.index(dependency)
                cycle = stack[start:] + [dependency]
                if cycle not in cycles:
                    cycles.append(cycle)
        stack.pop()
        state[node] = 2

    for identifier in sorted(graph):
        if state.get(identifier, 0) == 0:
            visit(identifier)
    return cycles


def duplicate_source_owners(entries: Iterable[dict[str, Any]]) -> dict[str, list[str]]:
    owners: dict[str, list[str]] = defaultdict(list)
    for module in entries:
        identifier = str(module.get("id", "unknown"))
        target = str(module.get("target", ""))
        kind = str(module.get("kind", ""))
        aggregate = any(token in (identifier + " " + target + " " + kind).lower()
                        for token in ("aggregate", "group", "core"))
        if aggregate:
            continue
        for key in ("source", "sources"):
            for source in _strings(module.get(key)):
                normalized = source.strip().replace("\\", "/")
                if normalized and "*" not in normalized and " " not in normalized:
                    owners[normalized].append(identifier)
    return {path: sorted(set(names)) for path, names in owners.items() if len(set(names)) > 1}


def validate_binding(binding: dict[str, Any], expected_repository: str | None = None) -> list[str]:
    errors: list[str] = []
    if binding.get("schema") != "ivhs.monolith-binding.v1":
        errors.append("binding schema must be ivhs.monolith-binding.v1")
    if binding.get("architecture_style") != "modular-monolith":
        errors.append("architecture_style must be modular-monolith")
    repository = binding.get("repository")
    if not isinstance(repository, str) or "/" not in repository:
        errors.append("repository must use owner/name form")
    elif expected_repository and repository != expected_repository:
        errors.append(f"binding repository {repository!r} does not match checkout {expected_repository!r}")

    capabilities = binding.get("canonical_capabilities")
    if not isinstance(capabilities, list) or not capabilities:
        errors.append("canonical_capabilities must be a non-empty array")
    elif any(not isinstance(value, str) or not value.strip() for value in capabilities):
        errors.append("canonical_capabilities must contain non-empty strings")
    elif len(capabilities) != len(set(capabilities)):
        errors.append("canonical_capabilities contains duplicates")

    model = binding.get("module_model")
    if not isinstance(model, dict) or not isinstance(model.get("composition_root"), str) or not model["composition_root"].strip():
        errors.append("module_model.composition_root must name the canonical composition root")
    if not isinstance(model, dict) or not isinstance(model.get("dependency_rule"), str) or not model["dependency_rule"].strip():
        errors.append("module_model.dependency_rule must be explicit")

    gates = binding.get("migration_gates")
    if not isinstance(gates, list) or not gates:
        errors.append("migration_gates must be a non-empty array")
    return errors


def _path_exists(root: Path, raw_path: str) -> bool:
    candidate = raw_path.strip()
    if not candidate or " " in candidate:
        return True
    candidate = candidate.replace("\\", "/")
    if any(char in candidate for char in "*?[]"):
        return any(root.glob(candidate))
    return (root / candidate.rstrip("/")).exists()


def _declared_paths(entries: list[dict[str, Any]]) -> list[str]:
    result: list[str] = []
    for module in entries:
        for key in ("path", "paths", "source", "sources", "current_paths",
                    "path_anchors", "tests", "compatibility_paths"):
            result.extend(_strings(module.get(key)))
    return sorted(set(path for path in result if path.strip()))


def _find_files(root: Path, patterns: tuple[str, ...], limit: int = 200) -> list[Path]:
    found: list[Path] = []
    for pattern in patterns:
        for path in root.glob(pattern):
            if path.is_file() and not any(part in SKIP_DIRS for part in path.relative_to(root).parts):
                found.append(path)
                if len(found) >= limit:
                    return found
    return found


def audit_repository(root: Path) -> dict[str, Any]:
    root = root.resolve()
    errors: list[str] = []
    warnings: list[str] = []
    gates: list[dict[str, str]] = []

    def add(number: int, name: str, status: str, detail: str) -> None:
        gates.append({"gate": f"{number:02d}", "name": name, "status": status, "detail": detail})

    binding, binding_error = read_json(root / BINDING_PATH)
    if binding_error:
        errors.append(binding_error)
        binding = {}
    expected_repo = os.environ.get("GITHUB_REPOSITORY")
    binding_errors = validate_binding(binding, expected_repo) if binding else []
    errors.extend(binding_errors)

    composition = (binding.get("module_model") or {}).get("composition_root", "") if binding else ""
    add(1, "Composition root", "PASS" if composition else "FAIL",
        str(composition) if composition else "No canonical composition root is declared.")

    inventory = None
    inventory_path = None
    for candidate in INVENTORY_CANDIDATES:
        if (root / candidate).is_file():
            inventory, inventory_error = read_json(root / candidate)
            inventory_path = candidate
            if inventory_error:
                errors.append(inventory_error)
            break
    entries = _module_entries(inventory or {})
    if inventory is None:
        errors.append("no module inventory found in .architecture/ or .vhs/")
        add(2, "Subsystem inventory", "FAIL", "No module/layer inventory was found.")
    else:
        ids = [item.get("id") for item in entries if isinstance(item.get("id"), str)]
        duplicate_ids = sorted({item for item in ids if ids.count(item) > 1})
        if duplicate_ids:
            errors.append("duplicate module identifiers: " + ", ".join(duplicate_ids))
        cycles = find_dependency_cycles(entries)
        if cycles:
            errors.append("dependency cycle(s): " + "; ".join(" -> ".join(cycle) for cycle in cycles))
        add(2, "Subsystem inventory", "PASS" if entries and not duplicate_ids else "WARN",
            f"{inventory_path.as_posix()}: {len(entries)} declared modules/layers; IDs unique={not bool(duplicate_ids)}.")

    contracts = binding.get("integration_contracts", []) if binding else []
    if isinstance(contracts, list) and contracts:
        malformed = [str(index) for index, item in enumerate(contracts)
                     if not isinstance(item, dict) or not item.get("peer") or not item.get("boundary")]
        status = "WARN" if malformed else "PASS"
        detail = f"{len(contracts)} versioned peer boundaries declared."
        if malformed:
            detail += " Missing peer/boundary in entries: " + ", ".join(malformed)
            warnings.append("some integration contract entries need peer and boundary fields")
    else:
        status, detail = "WARN", "No explicit integration_contracts array; API boundaries need inventory."
        warnings.append("integration_contracts are not declared")
    add(3, "API and internal contracts", status, detail)

    duplicate_sources = duplicate_source_owners(entries)
    if duplicate_sources:
        warnings.append("source files have multiple non-aggregate owners: " +
                        "; ".join(f"{path} ({', '.join(owners)})" for path, owners in duplicate_sources.items()))
    add(4, "Single implementation ownership", "WARN" if duplicate_sources else "PASS",
        (f"{len(duplicate_sources)} source path(s) have multiple owners." if duplicate_sources
         else "No duplicate source ownership detected in the module inventory."))

    has_schema = any((root / directory).is_dir() for directory in ("schemas", "contracts", ".architecture"))
    binding_schema = (root / ".architecture/monolith-binding.v1.schema.json").is_file()
    add(5, "Shared models and configuration", "PASS" if has_schema else "WARN",
        "Versioned architecture binding exists; JSON schemas/contracts directory present="
        + str(has_schema) + "; binding schema file present=" + str(binding_schema) + ".")
    if not has_schema:
        warnings.append("no shared schema/configuration directory was found")

    cmake_files = _find_files(root, ("CMakeLists.txt", "**/CMakeLists.txt"), limit=500)
    static_targets = []
    for path in cmake_files:
        try:
            content = path.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        if re.search(r"add_library\s*\([^)]*\bSTATIC\b", content, re.IGNORECASE | re.DOTALL):
            static_targets.append(path.relative_to(root).as_posix())
    if cmake_files:
        status = "PASS" if static_targets else "WARN"
        detail = (f"Explicit STATIC targets found in {len(static_targets)} CMake file(s)."
                  if static_targets else "CMake is present, but no explicit STATIC target declaration was detected.")
        if not static_targets:
            warnings.append("native static-linking policy needs explicit evidence or a documented exception")
    else:
        status, detail = "N/A", "No CMake project detected; static linking is not imposed on this repository."
    add(6, "Static-linking policy", status, detail)

    compatibility = [path for module in entries for path in _strings(module.get("compatibility_paths"))]
    missing_compatibility = [path for path in compatibility if not _path_exists(root, path)]
    if missing_compatibility:
        warnings.append("compatibility paths absent from checkout: " + ", ".join(missing_compatibility))
    status = "WARN" if missing_compatibility else "PASS"
    detail = (f"{len(compatibility)} compatibility path(s) explicitly inventoried; "
              f"{len(missing_compatibility)} missing." if compatibility
              else "No compatibility_paths declared in the module inventory.")
    add(7, "Legacy adapters and shims", status, detail)

    test_files = _find_files(root, ("tests/**/*", "test/**/*", "**/Tests/**/*"), limit=500)
    module_tests = sum(bool(_strings(module.get("tests"))) for module in entries)
    status = "PASS" if test_files else "WARN"
    detail = f"{len(test_files)} test file(s) discovered; {module_tests} module entries reference tests."
    if not test_files:
        warnings.append("no test files discovered under tests/, test/ or native Tests/")
    add(8, "Inter-module and conformance tests", status, detail)

    build_files = [name for name in BUILD_MARKERS if (root / name).is_file()]
    release_files = _find_files(root, (".github/workflows/release*.yml", ".github/workflows/release*.yaml",
                                       ".github/workflows/publish*.yml", ".github/workflows/publish*.yaml"), limit=100)
    workflow_files = _find_files(root, (".github/workflows/*.yml", ".github/workflows/*.yaml"), limit=500)
    build_status = "PASS" if build_files and (release_files or workflow_files) else "WARN"
    build_detail = (f"Build descriptors: {', '.join(build_files) or 'none'}; "
                    f"release workflows: {len(release_files)}; total workflows: {len(workflow_files)}.")
    if build_status == "WARN":
        warnings.append("build/release evidence is incomplete")
    add(9, "Unified build and reproducible release", build_status, build_detail)

    missing_paths = [path for path in _declared_paths(entries) if not _path_exists(root, path)]
    if missing_paths:
        warnings.append("module inventory references paths not present in checkout: " + ", ".join(missing_paths[:30]))
    status = "PASS" if inventory is not None and not errors else "WARN"
    add(10, "Architecture drift detection", status,
        f"Read-only gate ran against checkout; {len(missing_paths)} declared path(s) absent; "
        f"{len(errors)} hard error(s), {len(warnings)} warning(s).")

    return {
        "repository": binding.get("repository") if binding else None,
        "binding": BINDING_PATH.as_posix(),
        "inventory": inventory_path.as_posix() if inventory_path else None,
        "gates": gates,
        "errors": errors,
        "warnings": warnings,
        "ok": not errors,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--check", action="store_true", help="Return non-zero for structural contract errors.")
    parser.add_argument("--json", action="store_true", help="Print machine-readable report.")
    args = parser.parse_args()

    report = audit_repository(args.root)
    if args.json:
        print(json.dumps(report, indent=2, ensure_ascii=False))
    else:
        print(f"Architecture execution gate: {report.get('repository') or args.root.name}")
        for gate in report["gates"]:
            print(f"[{gate['status']:4}] {gate['gate']} {gate['name']}: {gate['detail']}")
        for warning in report["warnings"]:
            print(f"WARNING: {warning}")
        for error in report["errors"]:
            print(f"ERROR: {error}")
        print("RESULT: " + ("PASS" if report["ok"] else "FAIL"))
    return 0 if report["ok"] or not args.check else 1


if __name__ == "__main__":
    raise SystemExit(main())
