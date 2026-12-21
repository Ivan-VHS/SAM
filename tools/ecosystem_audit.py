#!/usr/bin/env python3
"""Read-only local audit for the SAM-configured GitHub repository fleet."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CONFIG = ROOT / ".github" / "federation-repos.json"
LFS_POINTER = b"version https://git-lfs.github.com/spec/v1\n"
USES_RE = re.compile(r"^\s*(?:-\s*)?uses:\s*([^\s#]+)", re.MULTILINE)
SHA_RE = re.compile(r"^[0-9a-fA-F]{40}$")


def run_git(repo: Path, args: list[str], *, input_text: str | None = None,
            timeout: int = 60) -> subprocess.CompletedProcess[str] | None:
    if shutil.which("git") is None:
        return None
    try:
        return subprocess.run(
            ["git", "-C", str(repo), *args],
            input=input_text,
            text=True,
            capture_output=True,
            check=False,
            timeout=timeout,
        )
    except (OSError, subprocess.TimeoutExpired):
        return None


def directory_size(path: Path) -> int:
    total = 0
    if not path.exists():
        return 0
    for root, _dirs, files in os.walk(path):
        for name in files:
            try:
                total += (Path(root) / name).stat().st_size
            except OSError:
                continue
    return total


def workflow_inventory(repo: Path) -> dict[str, Any]:
    workflow_dir = repo / ".github" / "workflows"
    files = sorted([*workflow_dir.rglob("*.yml"), *workflow_dir.rglob("*.yaml")]) if workflow_dir.is_dir() else []
    records: list[dict[str, Any]] = []
    fingerprints: dict[str, list[str]] = defaultdict(list)
    unpinned: list[dict[str, str]] = []
    missing_permissions: list[str] = []
    missing_concurrency: list[str] = []
    workflows_without_timeout: list[str] = []

    for path in files:
        try:
            content = path.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            continue
        relative = path.relative_to(repo).as_posix()
        digest = hashlib.sha256(content.encode("utf-8")).hexdigest()
        fingerprints[digest].append(relative)
        records.append({"path": relative, "sha256": digest, "bytes": len(content.encode("utf-8"))})

        if not re.search(r"^\s*permissions\s*:", content, re.MULTILINE):
            missing_permissions.append(relative)
        if not re.search(r"^concurrency:\s*$", content, re.MULTILINE):
            missing_concurrency.append(relative)
        if not re.search(r"^\s+timeout-minutes:\s*\d+", content, re.MULTILINE):
            workflows_without_timeout.append(relative)

        for match in USES_RE.finditer(content):
            action_ref = match.group(1).strip("'\"")
            if action_ref.startswith(("./", "docker://")) or "$" + "{{" in action_ref:
                continue
            if "@" not in action_ref:
                unpinned.append({"path": relative, "uses": action_ref, "pin": "missing"})
                continue
            revision = action_ref.rsplit("@", 1)[1]
            if not SHA_RE.fullmatch(revision):
                unpinned.append({"path": relative, "uses": action_ref, "pin": "tag-or-ref"})

    duplicate_groups = [
        {"sha256": digest, "paths": paths, "copies": len(paths)}
        for digest, paths in sorted(fingerprints.items()) if len(paths) > 1
    ]
    return {
        "workflow_count": len(records),
        "workflow_bytes": sum(item["bytes"] for item in records),
        "workflows": records,
        "duplicate_workflow_groups": duplicate_groups,
        "duplicate_workflow_copies": sum(group["copies"] - 1 for group in duplicate_groups),
        "unpinned_action_refs": unpinned,
        "unpinned_action_ref_count": len(unpinned),
        "workflows_without_explicit_permissions": missing_permissions,
        "workflows_without_concurrency": missing_concurrency,
        "workflows_without_any_timeout_minutes": workflows_without_timeout,
    }


def large_git_blobs(repo: Path, threshold_bytes: int) -> list[dict[str, Any]]:
    listing = run_git(repo, ["rev-list", "--objects", "--all"], timeout=120)
    if listing is None or listing.returncode != 0 or not listing.stdout.strip():
        return []

    objects: list[tuple[str, str]] = []
    seen: set[str] = set()
    for line in listing.stdout.splitlines():
        parts = line.split(" ", 1)
        oid = parts[0]
        path = parts[1] if len(parts) == 2 else ""
        if oid not in seen:
            seen.add(oid)
            objects.append((oid, path))

    large: list[dict[str, Any]] = []
    batch_size = 4000
    for offset in range(0, len(objects), batch_size):
        chunk = objects[offset:offset + batch_size]
        payload = "\n".join(oid for oid, _path in chunk) + "\n"
        checked = run_git(repo, ["cat-file", "--batch-check=%(objecttype) %(objectsize)"],
                          input_text=payload, timeout=120)
        if checked is None or checked.returncode != 0:
            break
        for (oid, path), line in zip(chunk, checked.stdout.splitlines()):
            fields = line.split()
            if len(fields) < 2 or fields[0] != "blob":
                continue
            try:
                size = int(fields[1])
            except ValueError:
                continue
            if size >= threshold_bytes:
                large.append({"oid": oid, "path": path, "bytes": size})

    return sorted(large, key=lambda item: item["bytes"], reverse=True)[:50]


def git_metrics(repo: Path, stale_days: int, large_object_mib: int) -> dict[str, Any]:
    head = run_git(repo, ["rev-parse", "HEAD"])
    if head is None or head.returncode != 0:
        return {"git_available": False, "git_error": "not a readable Git working tree"}

    common_dir_result = run_git(repo, ["rev-parse", "--git-common-dir"])
    common_dir_raw = common_dir_result.stdout.strip() if common_dir_result and common_dir_result.returncode == 0 else ".git"
    common_dir = Path(common_dir_raw)
    if not common_dir.is_absolute():
        common_dir = (repo / common_dir).resolve()

    status = run_git(repo, ["status", "--porcelain", "--untracked-files=normal"])
    current_branch_result = run_git(repo, ["branch", "--show-current"])
    current_branch = current_branch_result.stdout.strip() if current_branch_result and current_branch_result.returncode == 0 else ""
    default_ref_result = run_git(repo, ["symbolic-ref", "--quiet", "--short", "refs/remotes/origin/HEAD"])
    default_branch = (
        default_ref_result.stdout.strip().split("/", 1)[1]
        if default_ref_result and default_ref_result.returncode == 0 and "/" in default_ref_result.stdout.strip()
        else current_branch
    )
    branches_result = run_git(
        repo,
        ["for-each-ref", "--format=%(refname:short)%09%(committerdate:unix)%09%(upstream:short)%09%(upstream:track)", "refs/heads"],
    )
    now = datetime.now(timezone.utc).timestamp()
    stale_before = now - stale_days * 86400
    branches: list[dict[str, Any]] = []
    if branches_result and branches_result.returncode == 0:
        for line in branches_result.stdout.splitlines():
            fields = line.split("\t", 3)
            if len(fields) < 2:
                continue
            name = fields[0]
            try:
                committed_at = int(fields[1])
            except ValueError:
                continue
            upstream = fields[2] if len(fields) > 2 else ""
            track = fields[3] if len(fields) > 3 else ""
            branches.append({
                "name": name,
                "committed_at": datetime.fromtimestamp(committed_at, timezone.utc).isoformat(),
                "age_days": max(0, int((now - committed_at) / 86400)),
                "upstream": upstream or None,
                "tracking": track or None,
                "stale_untracked_candidate": (
                    name != default_branch and committed_at < stale_before and not upstream
                ),
            })

    tracked = run_git(repo, ["ls-files", "-z"])
    lfs_pointer_paths: list[str] = []
    if tracked and tracked.returncode == 0:
        for raw in tracked.stdout.split("\0"):
            if not raw:
                continue
            path = repo / raw
            try:
                with path.open("rb") as stream:
                    prefix = stream.read(256)
                if prefix.startswith(LFS_POINTER):
                    lfs_pointer_paths.append(raw)
            except OSError:
                continue

    lfs_count: int | None = None
    lfs = run_git(repo, ["lfs", "ls-files", "--long"], timeout=60)
    if lfs and lfs.returncode == 0:
        lfs_count = sum(1 for line in lfs.stdout.splitlines() if line.strip())

    return {
        "git_available": True,
        "head": head.stdout.strip(),
        "current_branch": current_branch or None,
        "default_branch": default_branch or None,
        "dirty_worktree": bool(status and status.stdout.strip()),
        "git_common_dir": str(common_dir),
        "git_common_dir_bytes": directory_size(common_dir),
        "branch_count": len(branches),
        "branches": branches,
        "stale_branch_candidates": [branch["name"] for branch in branches if branch["stale_untracked_candidate"]],
        "lfs_pointer_files_in_worktree": lfs_pointer_paths,
        "lfs_pointer_count": len(lfs_pointer_paths),
        "git_lfs_tracked_object_count": lfs_count,
        "large_git_blobs": large_git_blobs(repo, large_object_mib * 1024 * 1024),
    }


def load_config(path: Path) -> list[str]:
    try:
        config = json.loads(path.read_text(encoding="utf-8"))
    except OSError as exc:
        raise ValueError(f"cannot read fleet config {path}: {exc}") from exc
    except json.JSONDecodeError as exc:
        raise ValueError(f"invalid fleet config JSON at {path}:{exc.lineno}:{exc.colno}: {exc.msg}") from exc

    repos = config.get("repositories") if isinstance(config, dict) else None
    if not isinstance(repos, list):
        raise ValueError("fleet config must contain a repositories array")
    names = []
    for item in repos:
        if not isinstance(item, dict) or not isinstance(item.get("repo"), str):
            continue
        if item.get("enabled") is True:
            names.append(item["repo"])
    if not names:
        raise ValueError("fleet config has no enabled repositories")
    return sorted(set(names))


def inspect_fleet(config_path: Path, repos_root: Path, stale_days: int,
                  large_object_mib: int) -> dict[str, Any]:
    names = load_config(config_path)
    reports: list[dict[str, Any]] = []
    for full_name in names:
        slug = full_name.rsplit("/", 1)[-1]
        path = (repos_root / slug).resolve()
        if not path.is_dir():
            reports.append({
                "repository": full_name,
                "path": str(path),
                "clone_status": "not-cloned",
                "workflow_count": 0,
                "git": {"git_available": False},
            })
            continue
        workflows = workflow_inventory(path)
        git = git_metrics(path, stale_days, large_object_mib)
        reports.append({
            "repository": full_name,
            "path": str(path),
            "clone_status": "cloned" if git.get("git_available") else "not-a-git-repository",
            **workflows,
            "git": git,
        })

    duplicate_map: dict[str, list[dict[str, str]]] = defaultdict(list)
    for report in reports:
        for workflow in report.get("workflows", []):
            duplicate_map[workflow["sha256"]].append({
                "repository": report["repository"], "path": workflow["path"]
            })
    cross_repo_duplicates = []
    for digest, locations in duplicate_map.items():
        repos = {item["repository"] for item in locations}
        if len(locations) > 1 and len(repos) > 1:
            cross_repo_duplicates.append({"sha256": digest, "copies": len(locations), "locations": locations})

    cloned = [report for report in reports if report["clone_status"] == "cloned"]
    return {
        "schema_version": 1,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "repos_root": str(repos_root.resolve()),
        "thresholds": {"stale_days": stale_days, "large_object_mib": large_object_mib},
        "summary": {
            "configured_repositories": len(reports),
            "cloned_repositories": len(cloned),
            "repositories_not_cloned": len(reports) - len(cloned),
            "workflow_files": sum(report.get("workflow_count", 0) for report in reports),
            "cross_repository_duplicate_groups": len(cross_repo_duplicates),
            "cross_repository_duplicate_copies": sum(group["copies"] - 1 for group in cross_repo_duplicates),
        },
        "cross_repository_duplicate_workflows": sorted(cross_repo_duplicates, key=lambda item: item["copies"], reverse=True),
        "repositories": reports,
    }


def human_bytes(value: int) -> str:
    amount = float(value)
    for unit in ("B", "KiB", "MiB", "GiB", "TiB"):
        if amount < 1024 or unit == "TiB":
            return f"{amount:.1f} {unit}"
        amount /= 1024
    return f"{value} B"


def render_markdown(report: dict[str, Any]) -> str:
    summary = report["summary"]
    lines = [
        "# SAM fleet compaction audit",
        "",
        f"Generated: `{report['generated_at']}`",
        f"Local clone root: `{report['repos_root']}`",
        "",
        "## Summary",
        "",
        f"- Configured repositories: **{summary['configured_repositories']}**",
        f"- Local clones inspected: **{summary['cloned_repositories']}**",
        f"- Missing local clones: **{summary['repositories_not_cloned']}**",
        f"- Workflow files inspected: **{summary['workflow_files']}**",
        f"- Cross-repository duplicate groups: **{summary['cross_repository_duplicate_groups']}**",
        "",
        "## Repository metrics",
        "",
        "| Repository | Clone | Workflows | `.git` size | Branches | Stale candidates | LFS pointers | Large Git blobs | Unpinned refs |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for item in report["repositories"]:
        git = item.get("git", {})
        lines.append(
            "| {repo} | {clone} | {workflows} | {git_size} | {branches} | {stale} | {lfs} | {large} | {unpinned} |".format(
                repo=item["repository"], clone=item["clone_status"],
                workflows=item.get("workflow_count", 0),
                git_size=human_bytes(git.get("git_common_dir_bytes", 0)) if git.get("git_available") else "—",
                branches=git.get("branch_count", 0),
                stale=len(git.get("stale_branch_candidates", [])),
                lfs=git.get("lfs_pointer_count", 0),
                large=len(git.get("large_git_blobs", [])),
                unpinned=item.get("unpinned_action_ref_count", 0),
            )
        )
    lines += ["", "## Cross-repository duplicate workflows", ""]
    duplicates = report["cross_repository_duplicate_workflows"]
    if not duplicates:
        lines.append("No byte-identical workflow files were found among the local clones inspected.")
    else:
        for group in duplicates:
            lines.append(f"### {group['copies']} copies — `{group['sha256'][:12]}`")
            for location in group["locations"]:
                lines.append(f"- `{location['repository']}:{location['path']}`")
            lines.append("")
    lines += [
        "## Safety boundary",
        "",
        "This report is read-only. Stale branches and large objects are review candidates, not deletion instructions. "
        "The audit does not rewrite Git history, prune refs, run garbage collection, modify LFS, or change GitHub settings.",
        "",
        "Metrics apply only to the local clones found beneath the selected root. Missing clones are reported as `not-cloned`; they are not treated as empty repositories.",
        "",
    ]
    return "\n".join(lines)


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Read-only GitHub repository fleet hygiene audit.")
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    parser.add_argument("--repos-root", type=Path, default=ROOT.parent,
                        help="directory containing one local clone per repository name")
    parser.add_argument("--stale-days", type=int, default=90)
    parser.add_argument("--large-object-mib", type=int, default=10)
    parser.add_argument("--format", choices=("text", "json", "markdown"), default="text")
    parser.add_argument("--output", type=Path, help="optional output file; stdout is used when omitted")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    if args.stale_days < 1 or args.large_object_mib < 1:
        print("ERROR: thresholds must be positive integers", file=sys.stderr)
        return 2
    try:
        report = inspect_fleet(args.config, args.repos_root, args.stale_days, args.large_object_mib)
    except ValueError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2

    if args.format == "json":
        output = json.dumps(report, ensure_ascii=False, indent=2) + "\n"
    elif args.format == "markdown":
        output = render_markdown(report)
    else:
        summary = report["summary"]
        rows = [
            "SAM Fleet Compaction Audit",
            f"Repositories: {summary['configured_repositories']} configured / {summary['cloned_repositories']} cloned",
            f"Workflows inspected: {summary['workflow_files']}",
            f"Cross-repository duplicate groups: {summary['cross_repository_duplicate_groups']}",
        ]
        for item in report["repositories"]:
            git = item.get("git", {})
            size = human_bytes(git.get("git_common_dir_bytes", 0)) if git.get("git_available") else "not measured"
            rows.append(
                f"- {item['repository']}: {item['clone_status']}; "
                f"{item.get('workflow_count', 0)} workflows; .git={size}; "
                f"stale branch candidates={len(git.get('stale_branch_candidates', []))}; "
                f"large blobs={len(git.get('large_git_blobs', []))}; "
                f"unpinned refs={item.get('unpinned_action_ref_count', 0)}"
            )
        rows.append("No files, refs, history, LFS objects, or GitHub settings were changed.")
        output = "\n".join(rows) + "\n"

    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(output, encoding="utf-8")
    else:
        print(output, end="" if output.endswith("\n") else "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
