"""Deterministic multi-repository release planning.

The planner validates a manifest and dependency DAG. It does not create tags,
publish packages, push commits, open PRs or deploy services.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .common import WorkbenchError, git


def _topological_order(records: dict[str, dict[str, Any]]) -> list[str]:
    indegree = {name: 0 for name in records}
    outgoing = {name: [] for name in records}
    for name, record in records.items():
        for dependency in record["depends_on"]:
            if dependency not in records:
                raise WorkbenchError(f"release train '{name}' depends on unknown repository '{dependency}'")
            indegree[name] += 1
            outgoing[dependency].append(name)
    ready = sorted(name for name, count in indegree.items() if count == 0)
    ordered: list[str] = []
    while ready:
        current = ready.pop(0)
        ordered.append(current)
        for child in sorted(outgoing[current]):
            indegree[child] -= 1
            if indegree[child] == 0:
                ready.append(child)
                ready.sort()
    if len(ordered) != len(records):
        cycle_members = sorted(name for name, count in indegree.items() if count > 0)
        raise WorkbenchError(f"release dependency cycle detected among: {', '.join(cycle_members)}")
    return ordered


def build_release_plan(manifest: str | Path, workspace: str | Path = ".") -> dict[str, Any]:
    workspace_root = Path(workspace).expanduser().resolve()
    if not workspace_root.is_dir():
        raise WorkbenchError(f"workspace directory does not exist: {workspace_root}")
    manifest_path = Path(manifest)
    if not manifest_path.is_absolute():
        manifest_path = (workspace_root / manifest_path).resolve()
    else:
        manifest_path = manifest_path.resolve()
    if workspace_root != manifest_path and workspace_root not in manifest_path.parents:
        raise WorkbenchError("release manifest must be located inside the workspace")
    try:
        data = json.loads(manifest_path.read_text(encoding="utf-8"))
    except OSError as exc:
        raise WorkbenchError(f"cannot read release manifest: {exc}") from exc
    except json.JSONDecodeError as exc:
        raise WorkbenchError(f"invalid release manifest JSON at line {exc.lineno}: {exc.msg}") from exc
    if not isinstance(data, dict) or data.get("schema") != "sam.release-train.v1":
        raise WorkbenchError("manifest schema must be 'sam.release-train.v1'")
    items = data.get("repositories")
    if not isinstance(items, list) or not items:
        raise WorkbenchError("release manifest must contain a non-empty repositories array")

    records: dict[str, dict[str, Any]] = {}
    for item in items:
        if not isinstance(item, dict):
            raise WorkbenchError("every release repository entry must be an object")
        name = item.get("name")
        relative = item.get("path")
        dependencies = item.get("depends_on", [])
        if not isinstance(name, str) or not name.strip():
            raise WorkbenchError("every release repository needs a non-empty name")
        if name in records:
            raise WorkbenchError(f"duplicate release repository name: {name}")
        if not isinstance(relative, str) or not relative:
            raise WorkbenchError(f"release repository '{name}' needs a relative path")
        relative_path = Path(relative.replace("\\\\", "/"))
        if relative_path.is_absolute() or ".." in relative_path.parts:
            raise WorkbenchError(f"release repository '{name}' path must stay inside the workspace")
        if not isinstance(dependencies, list) or not all(isinstance(dep, str) for dep in dependencies):
            raise WorkbenchError(f"release repository '{name}' depends_on must be a string array")
        path = (workspace_root / relative_path).resolve()
        if workspace_root != path and workspace_root not in path.parents:
            raise WorkbenchError(f"release repository '{name}' resolves outside the workspace")
        if not path.is_dir():
            raise WorkbenchError(f"release repository path does not exist: {relative}")
        records[name] = {
            "name": name,
            "path": relative,
            "depends_on": sorted(set(dependencies)),
            "directory": path,
        }

    order = _topological_order(records)
    repositories: list[dict[str, Any]] = []
    for name in order:
        record = records[name]
        path = record["directory"]
        try:
            revision = git(path, "rev-parse", "HEAD").strip()
            branch = git(path, "branch", "--show-current").strip() or "detached"
            dirty = bool(git(path, "status", "--porcelain=v1", "--untracked-files=normal").strip())
            latest_tag = git(path, "describe", "--tags", "--abbrev=0", check=False).strip() or None
            repository_state = "git-ready"
        except WorkbenchError:
            revision, branch, dirty, latest_tag = None, None, None, None
            repository_state = "not-a-git-repository"
        repositories.append({
            "name": name,
            "path": record["path"],
            "depends_on": record["depends_on"],
            "branch": branch,
            "revision": revision,
            "dirty": dirty,
            "latest_tag": latest_tag,
            "state": repository_state,
            "release_allowed": repository_state == "git-ready" and dirty is False,
        })

    return {
        "schema": "sam.workbench.release-train.v1",
        "workspace": str(workspace_root),
        "manifest": str(manifest_path),
        "release_order": order,
        "repositories": repositories,
        "execution": "plan-only; tag, publish, push and deploy operations are not implemented",
        "blocked": any(not item["release_allowed"] for item in repositories),
    }
