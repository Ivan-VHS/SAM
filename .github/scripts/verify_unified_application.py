#!/usr/bin/env python3
"""Validate the repository's single-application composition contract.

This is a structural gate, not a substitute for native builds or end-to-end tests.
It deliberately refuses to mark a product production-ready without release evidence.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
from pathlib import Path, PurePosixPath
from typing import Any

SCHEMA = "ivhs.unified-application.v1"
ORCHESTRATION = ("resolve", "plan", "execute", "commit")
IDENTIFIER = re.compile(r"^[a-z0-9]+(?:[.-][a-z0-9]+)*$")


class ContractError(Exception):
    pass


def require(condition: bool, message: str) -> None:
    if not condition:
        raise ContractError(message)


def repository_path(root: Path, raw_path: Any, label: str) -> Path:
    require(isinstance(raw_path, str) and bool(raw_path.strip()), f"{label}: path must be a non-empty string")
    require("\\" not in raw_path, f"{label}: use repository-relative POSIX paths")
    relative = PurePosixPath(raw_path)
    require(not relative.is_absolute(), f"{label}: absolute paths are forbidden")
    require(".." not in relative.parts, f"{label}: parent traversal is forbidden")
    target = (root / Path(*relative.parts)).resolve()
    require(target == root or root in target.parents, f"{label}: path escapes the repository")
    require(target.exists(), f"{label}: declared path does not exist: {raw_path}")
    return target


def validate(root: Path, manifest_path: Path) -> tuple[str, int, str]:
    require(manifest_path.is_file(), f"manifest not found: {manifest_path}")
    try:
        document = json.loads(manifest_path.read_text(encoding="utf-8"))
    except (UnicodeError, json.JSONDecodeError) as exc:
        raise ContractError(f"manifest is not valid UTF-8 JSON: {exc}") from exc

    require(isinstance(document, dict), "manifest root must be an object")
    require(document.get("schema") == SCHEMA, f"schema must be {SCHEMA}")
    require(document.get("version") == "1.0.0", "unsupported manifest version")
    repository = document.get("repository")
    require(isinstance(repository, str) and "/" in repository, "repository must use owner/name form")
    expected_repository = os.environ.get("GITHUB_REPOSITORY")
    if expected_repository:
        require(repository.lower() == expected_repository.lower(),
                f"manifest repository {repository!r} does not match {expected_repository!r}")

    application = document.get("application")
    require(isinstance(application, dict), "exactly one application object is required")
    app_id = application.get("id")
    require(isinstance(app_id, str) and IDENTIFIER.fullmatch(app_id) is not None,
            "application.id must be a lowercase stable identifier")
    require(isinstance(application.get("name"), str) and application["name"].strip(),
            "application.name is required")
    require(isinstance(application.get("kind"), str) and application["kind"].strip(),
            "application.kind is required")
    entrypoint = application.get("primary_entrypoint")
    repository_path(root, entrypoint, "application.primary_entrypoint")

    architecture = document.get("architecture")
    require(isinstance(architecture, dict), "architecture object is required")
    require(architecture.get("style") == "modular-monolith", "architecture.style must be modular-monolith")
    require(architecture.get("one_application_per_repository") is True,
            "one_application_per_repository must be true")
    require(isinstance(architecture.get("composition_rule"), str) and architecture["composition_rule"].strip(),
            "architecture.composition_rule is required")
    require(tuple(architecture.get("orchestration", [])) == ORCHESTRATION,
            "orchestration must be exactly resolve -> plan -> execute -> commit")
    require(isinstance(architecture.get("dependency_rule"), str) and architecture["dependency_rule"].strip(),
            "architecture.dependency_rule is required")

    modules = document.get("modules")
    require(isinstance(modules, list) and modules, "modules must be a non-empty array")
    ids: set[str] = set()
    paths: set[str] = set()
    for index, module in enumerate(modules):
        label = f"modules[{index}]"
        require(isinstance(module, dict), f"{label} must be an object")
        module_id = module.get("id")
        require(isinstance(module_id, str) and IDENTIFIER.fullmatch(module_id) is not None,
                f"{label}.id must be a lowercase stable identifier")
        require(module_id not in ids, f"duplicate module id: {module_id}")
        ids.add(module_id)
        module_path = module.get("path")
        require(isinstance(module_path, str), f"{label}.path is required")
        require(module_path not in paths, f"duplicate module path: {module_path}")
        paths.add(module_path)
        repository_path(root, module_path, f"{label}.path")
        require(isinstance(module.get("responsibility"), str) and module["responsibility"].strip(),
                f"{label}.responsibility is required")
        require(module.get("integration_state") in {
            "planned", "registered-not-yet-verified", "wired", "verified"
        }, f"{label}.integration_state is not recognized")

    ownership = document.get("capability_ownership")
    require(isinstance(ownership, dict), "capability_ownership is required")
    require(ownership.get("duplicates_allowed") is False,
            "capability ownership must prohibit duplicate owners")

    readiness = document.get("readiness")
    require(isinstance(readiness, dict), "readiness object is required")
    gaps = readiness.get("blocking_gaps")
    evidence = readiness.get("release_evidence")
    require(isinstance(gaps, list) and all(isinstance(item, str) and item.strip() for item in gaps),
            "readiness.blocking_gaps must be an array of non-empty explanations")
    require(isinstance(evidence, list), "readiness.release_evidence must be an array")
    production_ready = readiness.get("production_ready")
    require(isinstance(production_ready, bool), "readiness.production_ready must be boolean")
    if production_ready:
        require(not gaps, "production_ready cannot be true while blocking_gaps remain")
        require(bool(evidence), "production_ready requires release evidence")

    return app_id, len(modules), str(readiness.get("stage", "unspecified"))


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", default=".application/unified-app.v1.json")
    args = parser.parse_args()

    root = Path.cwd().resolve()
    manifest_path = (root / args.manifest).resolve()
    if root not in manifest_path.parents:
        print("ERROR: manifest path must remain inside the repository", file=sys.stderr)
        return 2

    try:
        app_id, module_count, stage = validate(root, manifest_path)
    except ContractError as exc:
        print(f"UNIFIED-APPLICATION ERROR: {exc}", file=sys.stderr)
        return 1

    print(f"UNIFIED-APPLICATION OK: {app_id}; {module_count} registered modules; stage={stage}")
    print("NOTE: structural contract passed; native build and end-to-end release evidence remain separate gates.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
