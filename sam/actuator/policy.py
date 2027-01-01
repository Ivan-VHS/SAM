"""Architecture, change-impact and merge-readiness probes."""
from __future__ import annotations
import fnmatch
import os
import re
import tomllib
from pathlib import Path, PurePosixPath, PureWindowsPath
from typing import Any, Iterable, Mapping
from .models import PactResult

_INCLUDE_RE = re.compile(r"^\s*#\s*include\s*[\"<]([^\">]+)[\">]")
_PYTHON_RE = re.compile(r"^\s*(?:from\s+([A-Za-z_][A-Za-z0-9_.]*)|import\s+([A-Za-z_][A-Za-z0-9_.]*))")
_JS_RE = re.compile(r"""(?:from\s+|import\s*\()\s*["']([^"']+)["']""")
_SOURCE_SUFFIXES = {".py", ".js", ".mjs", ".ts", ".tsx", ".cs", ".c", ".cc", ".cpp", ".h", ".hpp", ".go", ".rs", ".swift", ".php"}
_IGNORED_DIRS = {".git", ".venv", "venv", "__pycache__", "node_modules", "bin", "obj", "dist", "build"}

def load_toml(path: str | Path) -> PactResult[dict[str, Any]]:
    try:
        value = tomllib.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, tomllib.TOMLDecodeError) as exc:
        return PactResult.failure("CONFIG_INVALID", str(exc))
    if not isinstance(value, dict):
        return PactResult.failure("CONFIG_INVALID", "TOML root must be a table.")
    return PactResult.success(value)

def _matches(path: str, patterns: list[str]) -> bool:
    return any(fnmatch.fnmatchcase(path, pattern) for pattern in patterns)

def _extract_dependencies(source_path: str, text: str) -> list[str]:
    dependencies: list[str] = []
    for line in text.splitlines():
        include = _INCLUDE_RE.match(line)
        if include:
            raw = include.group(1).replace("\\", "/")
            resolved = os.path.normpath(str(PurePosixPath(source_path).parent / raw)).replace("\\", "/")
            dependencies.extend((resolved, raw))
            continue
        python_import = _PYTHON_RE.match(line)
        if python_import:
            module = python_import.group(1) or python_import.group(2)
            dependencies.append(module.replace(".", "/"))
            continue
        js_import = _JS_RE.search(line)
        if js_import:
            raw = js_import.group(1)
            if raw.startswith("."):
                raw = os.path.normpath(str(PurePosixPath(source_path).parent / raw)).replace("\\", "/")
            dependencies.append(raw)
    return dependencies

def probe_architectural_conformance(root: str | Path, rules_file: str | Path | None = None) -> PactResult[dict[str, Any]]:
    repo = Path(root).resolve()
    if not repo.is_dir():
        return PactResult.failure("REPO_ROOT_INVALID", f"Repository root is not a directory: {repo}")
    loaded = load_toml(Path(rules_file) if rules_file else repo / ".actuator" / "architecture.toml")
    if not loaded.ok:
        return PactResult.failure(loaded.code, loaded.details)
    rules = loaded.value.get("rules", [])
    if not isinstance(rules, list):
        return PactResult.failure("ARCH_RULES_INVALID", "'rules' must be an array of tables.")
    source_files: list[Path] = []
    for current, directories, filenames in os.walk(repo):
        directories[:] = sorted(
            name for name in directories
            if (name not in _IGNORED_DIRS and not name.startswith(".")) or name == ".actuator"
        )
        for filename in sorted(filenames):
            candidate = Path(current) / filename
            if candidate.suffix.lower() in _SOURCE_SUFFIXES:
                source_files.append(candidate)
    source_files.sort(key=lambda source: source.relative_to(repo).as_posix())
    violations: list[dict[str, Any]] = []
    evaluated_rules = 0
    for rule in rules:
        if not isinstance(rule, dict):
            return PactResult.failure("ARCH_RULES_INVALID", "Every architecture rule must be a table.")
        name = rule.get("name")
        from_patterns, forbidden, exceptions = rule.get("from", []), rule.get("to_not", []), rule.get("exceptions", [])
        if (not isinstance(name, str) or not name or not isinstance(from_patterns, list)
            or not isinstance(forbidden, list) or not isinstance(exceptions, list)
            or not all(isinstance(x, str) for x in from_patterns + forbidden + exceptions)):
            return PactResult.failure("ARCH_RULES_INVALID", "Rule name, from, to_not and exceptions must be strings.")
        evaluated_rules += 1
        for source in source_files:
            relative = source.relative_to(repo).as_posix()
            if not _matches(relative, from_patterns):
                continue
            try:
                dependencies = _extract_dependencies(relative, source.read_text(encoding="utf-8", errors="replace"))
            except OSError:
                continue
            for dependency in dependencies:
                blocked = _matches(dependency, forbidden) or any(
                    dependency == pattern.rstrip("/**")
                    or dependency.startswith(pattern.rstrip("*").rstrip("/") + "/")
                    for pattern in forbidden
                )
                if blocked and not _matches(dependency, exceptions):
                    violations.append({"rule": name, "file": relative, "dependency": dependency,
                                       "severity": str(rule.get("severity", "BLOCKER")).upper()})
    violations.sort(key=lambda item: (
        item["rule"], item["file"], item["dependency"], item["severity"]
    ))
    return PactResult.success({
        "valid": not violations, "rule_count": evaluated_rules,
        "source_file_count": len(source_files), "violation_count": len(violations),
        "violations": violations,
    })

def compute_impact_graph(changed_files: Iterable[str], targets: Mapping[str, list[str]]) -> dict[str, Any]:
    """Create a conservative, deterministic test plan from a repository diff.

    Git paths are expected to be canonical, repository-relative POSIX paths.
    Malformed, absolute or traversal-shaped input forces full verification rather
    than being normalized into a narrower target match.
    """
    valid: set[str] = set()
    unmatched: set[str] = set()
    for value in changed_files:
        raw = str(value)
        if not raw.strip():
            continue
        windows_path = PureWindowsPath(raw)
        segments = raw.split("/")
        unsafe = (
            raw != raw.strip()
            or "\\" in raw
            or "\x00" in raw
            or ":" in raw
            or raw.startswith("/")
            or windows_path.is_absolute()
            or bool(windows_path.drive)
            or any(segment in {"", ".", ".."} for segment in segments)
        )
        if unsafe:
            unmatched.add(raw)
        else:
            valid.add(raw)

    changed = sorted(valid | unmatched)
    planned: set[str] = {"sanity", "artifact-seal"}
    for path in sorted(valid):
        matched = False
        for pattern, target_names in targets.items():
            if fnmatch.fnmatchcase(path, pattern):
                planned.update(str(target) for target in target_names)
                matched = True
        if not matched:
            unmatched.add(path)

    if unmatched:
        planned.add("full-suite")
    unmapped = sorted(unmatched)
    return {"changed_files": changed, "targets": sorted(planned), "full_verification": bool(unmapped),
            "unmapped_files": unmapped, "sealing_required": True, "sanity_required": True}

def adjudicate_merge_readiness(
    gates: Mapping[str, bool | None],
    required_gates: Iterable[str] = ("architecture", "tests", "security", "artifact_integrity", "reviews"),
) -> dict[str, Any]:
    """Pure readiness decision. Missing or unknown evidence is never treated as approval."""
    required = tuple(dict.fromkeys(str(item) for item in required_gates))
    unknown = [name for name in required if name not in gates or gates[name] is None]
    invalid = [
        name for name in required
        if name in gates and gates[name] is not None and not isinstance(gates[name], bool)
    ]
    failed = [name for name in required if gates.get(name) is False]
    if unknown:
        return {"decision": "DENIED", "reason_code": "EVIDENCE_MISSING",
                "violations": [{"gate": name, "status": "UNKNOWN"} for name in unknown]}
    if invalid:
        return {"decision": "DENIED", "reason_code": "EVIDENCE_INVALID",
                "violations": [{"gate": name, "status": "INVALID_TYPE"} for name in invalid]}
    if failed:
        return {"decision": "DENIED", "reason_code": "GATE_FAILED",
                "violations": [{"gate": name, "status": "FAILED"} for name in failed]}
    return {"decision": "READY", "reason_code": "ALL_REQUIRED_GATES_PASSED", "violations": []}
