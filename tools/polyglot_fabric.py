#!/usr/bin/env python3
"""Polyglot Fabric: bounded parallel execution of repository-native toolchains.

The fabric coordinates native tools; it is not a universal interpreter or compiler.
Commands are explicit argv arrays and are always launched with shell=False.
"""
from __future__ import annotations

import argparse
import concurrent.futures
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

SCHEMA = "vhs.polyglot-fabric.v1"
MAX_LANES = 128
MAX_OUTPUT = 6000


class FabricError(ValueError):
    """Invalid manifest or unsafe workspace path."""


def inside(path: Path, root: Path) -> bool:
    try:
        path.resolve().relative_to(root.resolve())
        return True
    except ValueError:
        return False


def executable_exists(name: str, root: Path) -> bool:
    if not name:
        return False
    if os.path.isabs(name):
        return Path(name).is_file()
    if os.path.sep in name or (os.path.altsep and os.path.altsep in name):
        return (root / name).is_file()
    return shutil.which(name) is not None


def validate_manifest(manifest: Any, expected_id: str | None = None) -> dict[str, Any]:
    if not isinstance(manifest, dict) or manifest.get("schema") != SCHEMA:
        raise FabricError(f"manifest schema must be {SCHEMA}")
    repo_id = manifest.get("id")
    if not isinstance(repo_id, str) or not repo_id.strip():
        raise FabricError("manifest id must be a non-empty string")
    if expected_id and repo_id.casefold() != expected_id.casefold():
        raise FabricError(f"manifest id mismatch: expected {expected_id}, got {repo_id}")
    lanes = manifest.get("lanes")
    if not isinstance(lanes, list) or not lanes or len(lanes) > MAX_LANES:
        raise FabricError(f"lanes must contain between 1 and {MAX_LANES} entries")

    known: set[str] = set()
    for lane in lanes:
        if not isinstance(lane, dict):
            raise FabricError("each lane must be an object")
        lane_id = lane.get("id")
        argv = lane.get("argv")
        if not isinstance(lane_id, str) or not lane_id.strip() or lane_id in known:
            raise FabricError("lane ids must be unique, non-empty strings")
        known.add(lane_id)
        if not isinstance(argv, list) or not argv or not all(
            isinstance(part, str) and part for part in argv
        ):
            raise FabricError(f"{lane_id}: argv must be a non-empty string array")
        cwd = lane.get("cwd", ".")
        if not isinstance(cwd, str) or Path(cwd).is_absolute():
            raise FabricError(f"{lane_id}: cwd must be a relative path")
        dependencies = lane.get("depends_on", [])
        if not isinstance(dependencies, list) or not all(
            isinstance(item, str) for item in dependencies
        ):
            raise FabricError(f"{lane_id}: depends_on must be a string array")
        if lane_id in dependencies:
            raise FabricError(f"{lane_id}: self-dependency is invalid")
        requires = lane.get("requires", [])
        if not isinstance(requires, list) or not all(
            isinstance(item, str) and item for item in requires
        ):
            raise FabricError(f"{lane_id}: requires must be a string array")
        timeout = lane.get("timeout_seconds", 600)
        if not isinstance(timeout, int) or isinstance(timeout, bool) or timeout <= 0:
            raise FabricError(f"{lane_id}: timeout_seconds must be a positive integer")
        if not isinstance(lane.get("optional", True), bool):
            raise FabricError(f"{lane_id}: optional must be boolean")
        environment = lane.get("env", {})
        if not isinstance(environment, dict) or not all(
            isinstance(key, str) and isinstance(value, str)
            for key, value in environment.items()
        ):
            raise FabricError(f"{lane_id}: env must be a string-to-string object")
        build_key = lane.get("build_key", lane_id)
        if not isinstance(build_key, str) or not build_key or any(
            ch in build_key for ch in "/\\"
        ):
            raise FabricError(f"{lane_id}: build_key must be a simple name")

    for lane in lanes:
        unknown = set(lane.get("depends_on", [])) - known
        if unknown:
            raise FabricError(
                f"{lane['id']}: unknown dependencies: {', '.join(sorted(unknown))}"
            )

    indegree = {lane["id"]: len(lane.get("depends_on", [])) for lane in lanes}
    children: dict[str, list[str]] = {lane["id"]: [] for lane in lanes}
    for lane in lanes:
        for dependency in lane.get("depends_on", []):
            children[dependency].append(lane["id"])
    ready = [lane_id for lane_id, count in indegree.items() if count == 0]
    visited = 0
    while ready:
        current = ready.pop()
        visited += 1
        for child in children[current]:
            indegree[child] -= 1
            if indegree[child] == 0:
                ready.append(child)
    if visited != len(lanes):
        raise FabricError("lane dependency graph contains a cycle")
    return manifest


def load_manifest(path: Path) -> dict[str, Any]:
    try:
        if path.stat().st_size > 1_000_000:
            raise FabricError("manifest exceeds 1 MB")
        data = json.loads(path.read_text(encoding="utf-8"))
    except OSError as error:
        raise FabricError(f"cannot read manifest {path}: {error}") from error
    except json.JSONDecodeError as error:
        raise FabricError(f"invalid JSON manifest: {error}") from error
    return validate_manifest(data)


def expand_argv(argv: list[str], root: Path, python: str, build_dir: Path) -> list[str]:
    values = {"root": str(root), "python": python, "build_dir": str(build_dir)}
    result: list[str] = []
    for value in argv:
        try:
            result.append(value.format_map(values))
        except KeyError as error:
            raise FabricError(f"unknown command placeholder: {error.args[0]}") from error
    return result


def output_tail(stdout: str, stderr: str) -> str:
    combined = "".join((stdout or "", "\n" if stdout and stderr else "", stderr or ""))
    if len(combined) <= MAX_OUTPUT:
        return combined
    return "…[truncated]…\n" + combined[-MAX_OUTPUT:]


def run_lane(
    lane: dict[str, Any], root: Path, python: str, timeout_cap: int, dry_run: bool
) -> dict[str, Any]:
    lane_id = lane["id"]
    build_dir = root / "build" / "polyglot-fabric" / lane.get("build_key", lane_id)
    if not inside(build_dir, root):
        raise FabricError(f"{lane_id}: build directory escapes repository root")
    argv = expand_argv(lane["argv"], root, python, build_dir)
    cwd = (root / lane.get("cwd", ".")).resolve()
    if not inside(cwd, root):
        raise FabricError(f"{lane_id}: working directory escapes repository root")
    if not cwd.is_dir():
        return {
            "id": lane_id,
            "language": lane.get("language", "unspecified"),
            "status": "skipped" if lane.get("optional", True) else "failed",
            "reason": f"working directory does not exist: {lane.get('cwd', '.')}",
            "duration_seconds": 0.0,
        }

    record: dict[str, Any] = {
        "id": lane_id,
        "language": lane.get("language", "unspecified"),
        "command": argv,
        "cwd": str(cwd),
        "timeout_seconds": min(int(lane.get("timeout_seconds", 600)), timeout_cap),
    }
    if dry_run:
        record.update(status="planned", duration_seconds=0.0)
        return record

    required_tools = list(lane.get("requires", []))
    if not required_tools:
        required_tools = [argv[0]]
    missing = [tool for tool in required_tools if not executable_exists(tool, root)]
    if missing:
        record.update(
            status="skipped" if lane.get("optional", True) else "failed",
            duration_seconds=0.0,
            reason="missing toolchain: " + ", ".join(missing),
        )
        return record

    if any("{build_dir}" in item for item in lane["argv"]):
        build_dir.mkdir(parents=True, exist_ok=True)

    timeout = record["timeout_seconds"]
    started = time.perf_counter()
    try:
        completed = subprocess.run(
            argv,
            cwd=cwd,
            env={**os.environ, **lane.get("env", {})},
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout,
            check=False,
            shell=False,
            close_fds=True,
        )
        record.update(
            status="passed" if completed.returncode == 0 else "failed",
            exit_code=completed.returncode,
            duration_seconds=round(time.perf_counter() - started, 3),
            output=output_tail(completed.stdout, completed.stderr),
        )
    except subprocess.TimeoutExpired as error:
        stdout = error.stdout.decode("utf-8", "replace") if isinstance(
            error.stdout, bytes
        ) else (error.stdout or "")
        stderr = error.stderr.decode("utf-8", "replace") if isinstance(
            error.stderr, bytes
        ) else (error.stderr or "")
        record.update(
            status="failed",
            exit_code=124,
            duration_seconds=round(time.perf_counter() - started, 3),
            reason=f"timed out after {timeout}s",
            output=output_tail(stdout, stderr),
        )
    except OSError as error:
        record.update(
            status="failed",
            exit_code=126,
            duration_seconds=round(time.perf_counter() - started, 3),
            output=str(error),
        )
    return record


def run_fabric(
    root: Path, manifest: dict[str, Any], *, jobs: int, timeout_cap: int, dry_run: bool
) -> dict[str, Any]:
    started = time.perf_counter()
    started_at_utc = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    root = root.resolve()
    pending = {lane["id"]: lane for lane in manifest["lanes"]}
    by_id: dict[str, dict[str, Any]] = {}
    running: dict[concurrent.futures.Future[dict[str, Any]], str] = {}
    order = [lane["id"] for lane in manifest["lanes"]]

    with concurrent.futures.ThreadPoolExecutor(
        max_workers=jobs, thread_name_prefix="polyglot"
    ) as pool:
        while pending or running:
            for lane_id, lane in list(pending.items()):
                blocked = [
                    dep for dep in lane.get("depends_on", [])
                    if dep in by_id and by_id[dep]["status"] in {"failed", "skipped"}
                ]
                if blocked:
                    by_id[lane_id] = {
                        "id": lane_id,
                        "language": lane.get("language", "unspecified"),
                        "status": "skipped",
                        "reason": "dependency not passed: " + ", ".join(blocked),
                        "duration_seconds": 0.0,
                    }
                    del pending[lane_id]

            ready = [
                (lane_id, lane)
                for lane_id, lane in pending.items()
                if all(
                    by_id.get(dep, {}).get("status") in {"passed", "planned"}
                    for dep in lane.get("depends_on", [])
                )
            ]
            while ready and len(running) < jobs:
                lane_id, lane = ready.pop(0)
                future = pool.submit(
                    run_lane, lane, root, sys.executable, timeout_cap, dry_run
                )
                running[future] = lane_id
                del pending[lane_id]

            if running:
                completed, _ = concurrent.futures.wait(
                    running, return_when=concurrent.futures.FIRST_COMPLETED
                )
                for future in completed:
                    lane_id = running.pop(future)
                    try:
                        by_id[lane_id] = future.result()
                    except Exception as error:
                        by_id[lane_id] = {
                            "id": lane_id,
                            "status": "failed",
                            "duration_seconds": 0.0,
                            "reason": f"runner error: {type(error).__name__}: {error}",
                        }
            elif pending:
                for lane_id in list(pending):
                    by_id[lane_id] = {
                        "id": lane_id,
                        "status": "failed",
                        "duration_seconds": 0.0,
                        "reason": "scheduler could not resolve dependencies",
                    }
                    del pending[lane_id]

    results = [by_id[lane_id] for lane_id in order]
    statuses = {item["status"] for item in results}
    if dry_run:
        status = "planned"
    elif "failed" in statuses:
        status = "failed"
    elif statuses <= {"passed"}:
        status = "passed"
    elif "passed" in statuses:
        status = "partial"
    else:
        status = "unavailable"
    return {
        "schema": "vhs.polyglot-fabric.report.v1",
        "fabric": "Polyglot Fabric",
        "fabric_version": "1.0.0",
        "repository": manifest["id"],
        "name": manifest.get("name", manifest["id"]),
        "mode": "plan" if dry_run else "execute",
        "status": status,
        "parallel_workers": jobs,
        "started_at_utc": started_at_utc,
        "wall_seconds": round(time.perf_counter() - started, 3),
        "lanes": results,
    }


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Run repository-native language toolchains concurrently through Polyglot Fabric."
    )
    parser.add_argument(
        "--manifest",
        default=".vhs/polyglot-fabric.json",
        help="manifest path relative to repository root",
    )
    parser.add_argument(
        "--jobs",
        type=int,
        default=min(4, max(1, os.cpu_count() or 1)),
        help="maximum concurrent lanes (1..16)",
    )
    parser.add_argument(
        "--timeout", type=int, default=1800, help="maximum seconds per lane"
    )
    parser.add_argument(
        "--dry-run", action="store_true",
        help="validate and print the plan without executing commands",
    )
    parser.add_argument(
        "--json", action="store_true", help="emit a versioned JSON report"
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if not 1 <= args.jobs <= 16:
        raise SystemExit("--jobs must be between 1 and 16")
    if args.timeout <= 0:
        raise SystemExit("--timeout must be positive")
    root = Path(__file__).resolve().parents[1]
    manifest_path = (root / args.manifest).resolve()
    if not inside(manifest_path, root):
        raise SystemExit("manifest path escapes repository root")
    try:
        manifest = load_manifest(manifest_path)
        report = run_fabric(
            root, manifest, jobs=args.jobs, timeout_cap=args.timeout,
            dry_run=args.dry_run,
        )
    except FabricError as error:
        raise SystemExit(str(error)) from error

    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print(
            f"{report['fabric']} {report['fabric_version']} · "
            f"{report['repository']} · {report['mode']}"
        )
        for lane in report["lanes"]:
            label = lane.get("language", "unspecified")
            print(
                f"[{lane['status'].upper():11}] {lane['id']} · {label} "
                f"({lane.get('duration_seconds', 0):.3f}s)"
            )
            if lane.get("reason"):
                print(f"  {lane['reason']}")
            if lane.get("status") == "failed" and lane.get("output"):
                print(lane["output"])
        print(
            f"\nRESULT: {report['status'].upper()} · "
            f"wall {report['wall_seconds']:.3f}s · workers {report['parallel_workers']}"
        )

    return 0 if report["status"] in {"passed", "partial", "planned"} else (
        2 if report["status"] == "unavailable" else 1
    )


if __name__ == "__main__":
    raise SystemExit(main())
