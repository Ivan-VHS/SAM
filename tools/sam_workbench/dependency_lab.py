"""Dependency manifest and lockfile consistency analysis."""

from __future__ import annotations

import json
import re
import tomllib
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any

from .common import WorkbenchError, repo_root, tracked_paths, should_skip_path, resolve_repo_file

REQ_RE = re.compile(r"^\s*([A-Za-z0-9_.-]+)\s*(.*)$")
GO_REQUIRE_RE = re.compile(r"^\s*([^\s]+)\s+(v[^\s]+)")
WILDCARD_VERSION = re.compile(r"^(?:\*|latest|x|\^?0\.0\.0)$", re.IGNORECASE)


def _lock_candidates(manifest: Path) -> list[str]:
    name = manifest.name.lower()
    parent = manifest.parent
    if name == "package.json":
        return [str(parent / item) for item in ("package-lock.json", "npm-shrinkwrap.json", "pnpm-lock.yaml", "yarn.lock")]
    if name == "cargo.toml":
        return [str(parent / "Cargo.lock")]
    if name == "go.mod":
        return [str(parent / "go.sum")]
    if name == "pyproject.toml":
        return [str(parent / item) for item in ("uv.lock", "poetry.lock", "Pipfile.lock")]
    if name.endswith(".csproj"):
        return [str(parent / "packages.lock.json")]
    return []


def _python_requirements(path: Path) -> list[dict[str, str]]:
    entries: list[dict[str, str]] = []
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith(("#", "-", "git+")):
            continue
        match = REQ_RE.match(stripped)
        if match:
            entries.append({"name": match.group(1), "version": match.group(2).strip() or "unspecified"})
    return entries


def _parse_manifest(path: Path) -> tuple[str, list[dict[str, str]]]:
    name = path.name.lower()
    dependencies: list[dict[str, str]] = []
    if name == "package.json":
        data = json.loads(path.read_text(encoding="utf-8"))
        for section in ("dependencies", "devDependencies", "optionalDependencies", "peerDependencies"):
            values = data.get(section, {})
            if isinstance(values, dict):
                dependencies.extend(
                    {"name": key, "version": str(value), "group": section}
                    for key, value in sorted(values.items())
                )
        return "npm", dependencies
    if name == "pyproject.toml":
        data = tomllib.loads(path.read_text(encoding="utf-8"))
        project = data.get("project", {})
        for requirement in project.get("dependencies", []) if isinstance(project, dict) else []:
            match = REQ_RE.match(str(requirement))
            if match:
                dependencies.append({"name": match.group(1), "version": match.group(2).strip() or "unspecified", "group": "project"})
        optional = project.get("optional-dependencies", {}) if isinstance(project, dict) else {}
        if isinstance(optional, dict):
            for group, values in optional.items():
                for requirement in values if isinstance(values, list) else []:
                    match = REQ_RE.match(str(requirement))
                    if match:
                        dependencies.append({"name": match.group(1), "version": match.group(2).strip() or "unspecified", "group": str(group)})
        return "python", dependencies
    if name.startswith("requirements") and name.endswith(".txt"):
        return "pip-requirements", _python_requirements(path)
    if name == "cargo.toml":
        data = tomllib.loads(path.read_text(encoding="utf-8"))
        for group in ("dependencies", "dev-dependencies", "build-dependencies"):
            values = data.get(group, {})
            if isinstance(values, dict):
                for dep, spec in sorted(values.items()):
                    version = spec.get("version", "unspecified") if isinstance(spec, dict) else spec
                    dependencies.append({"name": dep, "version": str(version), "group": group})
        return "cargo", dependencies
    if name == "go.mod":
        text = path.read_text(encoding="utf-8", errors="replace")
        in_block = False
        for line in text.splitlines():
            stripped = line.strip()
            if stripped.startswith("require ("):
                in_block = True
                continue
            if in_block and stripped == ")":
                in_block = False
                continue
            if stripped.startswith("require ") and not stripped.endswith("("):
                stripped = stripped[len("require "):]
            if in_block or (stripped and not stripped.startswith(("module ", "go ", "toolchain ", "//", "replace ", "exclude "))):
                match = GO_REQUIRE_RE.match(stripped)
                if match:
                    dependencies.append({"name": match.group(1), "version": match.group(2), "group": "require"})
        return "go-mod", dependencies
    if name.endswith(".csproj"):
        root = ET.parse(path).getroot()
        for element in root.iter():
            if element.tag.split("}")[-1] == "PackageReference":
                dep = element.attrib.get("Include") or element.attrib.get("Update")
                version = element.attrib.get("Version", "")
                for child in element:
                    if child.tag.split("}")[-1] == "Version":
                        version = child.text or version
                if dep:
                    dependencies.append({"name": dep, "version": version or "central-managed", "group": "PackageReference"})
        return "dotnet", dependencies
    raise WorkbenchError(f"unsupported dependency manifest: {path.name}")


def analyze_dependencies(repo: str | Path) -> dict[str, Any]:
    root = repo_root(repo)
    paths = [item for item in tracked_paths(root) if not should_skip_path(item)]
    manifests = [
        item for item in paths
        if Path(item).name.lower() in {"package.json", "pyproject.toml", "cargo.toml", "go.mod"}
        or (Path(item).name.lower().startswith("requirements") and item.endswith(".txt"))
        or item.lower().endswith(".csproj")
    ]
    lock_paths = set(paths)
    records: list[dict[str, Any]] = []
    warnings: list[dict[str, str]] = []
    for relative in manifests:
        try:
            path = resolve_repo_file(root, relative)
            ecosystem, dependencies = _parse_manifest(path)
        except (OSError, ValueError, KeyError, TypeError, ET.ParseError, WorkbenchError) as exc:
            warnings.append({"path": relative, "code": "manifest-parse-error", "detail": str(exc)})
            continue
        candidates = _lock_candidates(path)
        present_locks = [candidate for candidate in candidates if candidate.replace("\\", "/") in lock_paths]
        if candidates and not present_locks:
            warnings.append({"path": relative, "code": "lockfile-missing", "detail": f"no recognized lockfile found; expected one of {', '.join(Path(item).name for item in candidates)}"})
        unpinned = [
            dep["name"] for dep in dependencies
            if WILDCARD_VERSION.match(dep.get("version", "").strip())
            or dep.get("version", "").strip() in {"", "unspecified"}
            or dep.get("version", "").strip().lower() == "latest"
        ]
        if unpinned:
            warnings.append({"path": relative, "code": "unbounded-version", "detail": f"{len(unpinned)} dependency declaration(s) have no useful version bound"})
        records.append({
            "path": relative,
            "ecosystem": ecosystem,
            "dependency_count": len(dependencies),
            "dependencies": dependencies,
            "lockfile_candidates": [Path(item).name for item in candidates],
            "lockfiles_found": [Path(item).name for item in present_locks],
            "unbounded_dependencies": sorted(set(unpinned)),
        })

    by_name: dict[str, list[dict[str, str]]] = {}
    for record in records:
        for dep in record["dependencies"]:
            by_name.setdefault(dep["name"].lower(), []).append(
                {"manifest": record["path"], "version": dep["version"], "ecosystem": record["ecosystem"]}
            )
    duplicates = [
        {"name": name, "declarations": rows}
        for name, rows in sorted(by_name.items()) if len(rows) > 1
    ]
    return {
        "schema": "sam.workbench.dependency-lab.v1",
        "repository": str(root),
        "manifest_count": len(records),
        "dependency_declarations": sum(item["dependency_count"] for item in records),
        "manifests": records,
        "duplicate_declarations": duplicates,
        "warnings": warnings,
        "upgrade_execution": "not-performed; this module reports evidence and never changes manifests or lockfiles",
    }
