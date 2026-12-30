#!/usr/bin/env python3
"""Validate this repository's evidence-backed language portfolio.

This tool inventories language surfaces; it does not infer that a file extension
or a design document proves a language feature is implemented.
"""
from __future__ import annotations

import argparse
import json
import sys
import tempfile
from collections import Counter
from pathlib import Path
from typing import Any

PROFILE_NAME = "LANGUAGE_PORTFOLIO.json"
SCHEMA = "ivhs.language-portfolio.v1"
MATURITY = {"implemented", "partial", "adapter", "specification", "documentation", "archival"}
FAMILIES = {
    "core-syntax", "types-contracts", "runtime-memory", "compiler-analysis",
    "backend-optimization", "standard-library", "tooling-ecosystem",
    "formal-ai-governance",
}
SKIP_DIRS = {".git", ".venv", "venv", "node_modules", "build", "dist", "__pycache__", ".pytest_cache", ".mypy_cache", ".ruff_cache"}
EXTENSIONS = {
    ".rpr": "Reaper",
    ".sil": "SAM Integration Language", ".opl": "OPL", ".ynf": "Ynifed-Core",
    ".ynq": "Ynifed Data Language", ".ptl": "Kremniy/PTL",
    ".py": "Python", ".c": "C", ".h": "C/C header",
    ".cpp": "C++", ".hpp": "C++ header", ".rs": "Rust",
    ".ts": "TypeScript", ".js": "JavaScript", ".mjs": "JavaScript",
    ".go": "Go", ".cs": "C#", ".kt": "Kotlin", ".swift": "Swift",
    ".zig": "Zig", ".hs": "Haskell", ".erl": "Erlang",
    ".php": "PHP", ".sql": "SQL", ".sh": "Shell", ".lua": "Lua",
    ".md": "Markdown", ".json": "JSON", ".yml": "YAML", ".yaml": "YAML",
    ".html": "HTML", ".css": "CSS",
}

def _repo_file(root: Path, raw: Any) -> Path:
    if not isinstance(raw, str) or not raw.strip():
        raise ValueError("evidence path must be a non-empty string")
    rel = Path(raw)
    if rel.is_absolute() or ".." in rel.parts:
        raise ValueError(f"evidence path escapes repository: {raw!r}")
    base = root.resolve()
    candidate = (base / rel).resolve()
    try:
        candidate.relative_to(base)
    except ValueError as exc:
        raise ValueError(f"evidence path escapes repository: {raw!r}") from exc
    if not candidate.is_file():
        raise ValueError(f"evidence file does not exist: {raw}")
    return candidate

def _discover_languages(root: Path) -> Counter[str]:
    counts: Counter[str] = Counter()
    for path in root.rglob("*"):
        if not path.is_file():
            continue
        try:
            rel = path.relative_to(root)
        except ValueError:
            continue
        if any(part in SKIP_DIRS for part in rel.parts):
            continue
        language = EXTENSIONS.get(path.suffix.lower())
        if language:
            counts[language] += 1
    return counts

def audit(root: Path) -> tuple[list[str], dict[str, Any]]:
    errors: list[str] = []
    profile_path = root / PROFILE_NAME
    if not profile_path.is_file():
        return [f"missing {PROFILE_NAME}"], {}
    try:
        profile = json.loads(profile_path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        return [f"cannot read {PROFILE_NAME}: {exc}"], {}

    if profile.get("schema") != SCHEMA:
        errors.append(f"schema must be {SCHEMA}")
    if profile.get("component_catalog") != "user-supplied-300-language-components-v1":
        errors.append("component_catalog must reference the 300-component language standard")
    if profile.get("component_count") != 300:
        errors.append("component_count must be exactly 300")
    repo = profile.get("repository")
    if not isinstance(repo, str) or not repo.endswith("/" + root.name):
        errors.append(f"repository must end with /{root.name}")

    surfaces = profile.get("surfaces")
    if not isinstance(surfaces, list) or not surfaces:
        errors.append("surfaces must be a non-empty array")
        surfaces = []

    ids: set[str] = set()
    verified_paths = 0
    for index, surface in enumerate(surfaces):
        prefix = f"surfaces[{index}]"
        if not isinstance(surface, dict):
            errors.append(f"{prefix} must be an object")
            continue
        surface_id = surface.get("id")
        if not isinstance(surface_id, str) or not surface_id:
            errors.append(f"{prefix}.id must be a non-empty string")
        elif surface_id in ids:
            errors.append(f"duplicate surface id: {surface_id}")
        else:
            ids.add(surface_id)
        for field in ("language", "role", "maturity", "capabilities", "feature_families", "source_evidence", "test_evidence", "limits"):
            if field not in surface:
                errors.append(f"{prefix}.{field} is required")
        maturity = surface.get("maturity")
        if maturity not in MATURITY:
            errors.append(f"{prefix}.maturity must be one of {sorted(MATURITY)}")
        families = surface.get("feature_families", [])
        if not isinstance(families, list):
            errors.append(f"{prefix}.feature_families must be an array")
        else:
            for family in families:
                if family not in FAMILIES:
                    errors.append(f"{prefix} has unknown feature family: {family!r}")
        if not isinstance(surface.get("capabilities"), list) or not surface.get("capabilities"):
            errors.append(f"{prefix}.capabilities must be a non-empty array")
        source_evidence = surface.get("source_evidence", [])
        test_evidence = surface.get("test_evidence", [])
        if not isinstance(source_evidence, list) or not source_evidence:
            errors.append(f"{prefix}.source_evidence must be a non-empty array")
            source_evidence = []
        if not isinstance(test_evidence, list):
            errors.append(f"{prefix}.test_evidence must be an array")
            test_evidence = []
        if maturity == "implemented" and not test_evidence:
            errors.append(f"{prefix}: implemented surfaces require test_evidence")
        for field, paths in (("source_evidence", source_evidence), ("test_evidence", test_evidence)):
            for raw in paths:
                try:
                    _repo_file(root, raw)
                    verified_paths += 1
                except ValueError as exc:
                    errors.append(f"{prefix}.{field}: {exc}")
        if not isinstance(surface.get("limits"), list):
            errors.append(f"{prefix}.limits must be an array")

    inventory = _discover_languages(root)
    summary = {
        "repository": repo,
        "surfaces": len(surfaces),
        "verified_evidence_files": verified_paths,
        "discovered_language_files": sum(inventory.values()),
        "discovered_languages": dict(sorted(inventory.items())),
        "maturity_counts": dict(sorted(Counter(s.get("maturity", "invalid") for s in surfaces if isinstance(s, dict)).items())),
    }
    return errors, summary

def self_test() -> None:
    with tempfile.TemporaryDirectory() as temp:
        root = Path(temp)
        (root / "evidence.txt").write_text("ok", encoding="utf-8")
        assert _repo_file(root, "evidence.txt").is_file()
        for bad in ("../outside.txt", "/etc/passwd", ""):
            try:
                _repo_file(root, bad)
            except ValueError:
                pass
            else:
                raise AssertionError(f"unsafe evidence path accepted: {bad!r}")
    assert EXTENSIONS[".rpr"] == "Reaper"
    assert EXTENSIONS[".sil"] == "SAM Integration Language"
    assert EXTENSIONS[".ynq"] == "Ynifed Data Language"
    assert "formal-ai-governance" in FAMILIES
    print("self-test: PASS (path confinement, language suffix map, feature families)")

def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--check", action="store_true", help="validate profile and evidence paths")
    group.add_argument("--self-test", action="store_true", help="run validator self-tests")
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parent)
    args = parser.parse_args()
    if args.self_test:
        self_test()
        return 0
    errors, summary = audit(args.root.resolve())
    if errors:
        for error in errors:
            print(f"ERROR: {error}", file=sys.stderr)
        return 1
    print(f"LANGUAGE PORTFOLIO PASS: {summary['repository']}")
    print(f"surfaces: {summary['surfaces']} | evidence files: {summary['verified_evidence_files']}")
    print(f"discovered source/document files: {summary['discovered_language_files']}")
    print("maturity: " + ", ".join(f"{k}={v}" for k, v in summary["maturity_counts"].items()))
    print("languages: " + ", ".join(f"{k}={v}" for k, v in summary["discovered_languages"].items()))
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
