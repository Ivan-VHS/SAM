#!/usr/bin/env python3
"""Check that every tracked source language has an applicable agent instruction.

Uses only the Python standard library and the checked-out Git index. It verifies
coverage metadata; it does not claim to compile or test the source languages.
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MANIFEST = ROOT / ".github" / "language-engineering.v1.json"
INSTRUCTIONS = ROOT / ".github" / "instructions" / "polyglot-engineering.instructions.md"
KNOWN_SOURCE_EXTENSIONS = {
    "c", "h", "cpp", "hpp", "cc", "cxx", "hxx", "py", "rpr", "swift",
    "mjs", "js", "ts", "tsx", "rs", "sh", "s", "asm", "lua", "css",
    "html", "go", "sql", "kt", "kts", "cs", "erl", "hs", "php", "zig",
    "slint", "qss",
}
REQUIRED_EVIDENCE = {"positive", "negative", "boundary", "deterministic_replay"}


def fail(message: str) -> None:
    print(f"LANGUAGE_HARNESS:FAIL: {message}", file=sys.stderr)


def tracked_files() -> list[str]:
    result = subprocess.run(
        ["git", "ls-files", "-z"],
        cwd=ROOT,
        check=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    return [item.decode("utf-8", errors="strict") for item in result.stdout.split(b"\0") if item]


def main() -> int:
    errors: list[str] = []
    try:
        manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        fail(f"cannot read manifest: {exc}")
        return 1

    if manifest.get("schema_version") != 1:
        errors.append("schema_version must be 1")
    languages = manifest.get("languages")
    if not isinstance(languages, list) or not languages:
        errors.append("languages must be a non-empty array")
        languages = []

    try:
        instruction_text = INSTRUCTIONS.read_text(encoding="utf-8")
    except OSError as exc:
        fail(f"cannot read path-specific instructions: {exc}")
        return 1

    frontmatter = re.match(r"\A---\s*\n(.*?)\n---\s*\n", instruction_text, re.DOTALL)
    if not frontmatter:
        errors.append("instruction file must start with YAML frontmatter")
        apply_to: list[str] = []
    else:
        match = re.search(r'^applyTo:\s*["\']?(.+?)["\']?\s*$', frontmatter.group(1), re.MULTILINE)
        apply_to = [item.strip().strip('"\'') for item in match.group(1).split(",")] if match else []
        if not apply_to:
            errors.append("applyTo must list path globs")

    files = tracked_files()
    actual_by_extension: dict[str, list[str]] = {}
    for path in files:
        suffix = Path(path).suffix.lower().lstrip(".")
        if suffix in KNOWN_SOURCE_EXTENSIONS:
            actual_by_extension.setdefault(suffix, []).append(path)

    declared: set[str] = set()
    for entry in languages:
        if not isinstance(entry, dict):
            errors.append("each language entry must be an object")
            continue
        name = entry.get("name")
        owner = entry.get("owner")
        extensions = entry.get("extensions")
        evidence = set(entry.get("required_evidence", []))
        if not isinstance(name, str) or not name.strip():
            errors.append("language entry has no name")
        if not isinstance(owner, str) or not owner.strip():
            errors.append(f"{name or 'unnamed language'} has no canonical owner")
        if not isinstance(extensions, list) or not extensions:
            errors.append(f"{name or 'unnamed language'} has no extensions")
            continue
        if not REQUIRED_EVIDENCE.issubset(evidence):
            errors.append(f"{name} must require positive, negative, boundary and deterministic_replay evidence")
        for extension in extensions:
            ext = str(extension).lower().lstrip(".")
            declared.add(ext)
            if ext not in actual_by_extension:
                errors.append(f"declared extension .{ext} has no tracked source file")
            if not any(pattern.endswith(f"*.{ext}") for pattern in apply_to):
                errors.append(f"path instructions do not cover .{ext}")

    unclassified = sorted(set(actual_by_extension) - declared)
    if unclassified:
        errors.append("tracked source extensions without an owner/instruction: " + ", ".join("." + x for x in unclassified))

    unknown = sorted(declared - KNOWN_SOURCE_EXTENSIONS)
    if unknown:
        errors.append("manifest uses unknown extension(s): " + ", ".join("." + x for x in unknown))

    if errors:
        for error in errors:
            fail(error)
        return 1

    print(
        "LANGUAGE_HARNESS:PASS "
        f"languages={len(languages)} "
        f"extensions={len(declared)} "
        f"tracked_source_files={sum(len(actual_by_extension[x]) for x in declared)}"
    )
    print("Coverage only: native compilers, tests and sanitizer workflows remain authoritative for runtime evidence.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
