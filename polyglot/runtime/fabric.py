#!/usr/bin/env python3
"""Polyglot Runtime Fabric: explicit parallel checks and supervised workers.

Usage:
  python polyglot/runtime/fabric.py validate
  python polyglot/runtime/fabric.py doctor
  python polyglot/runtime/fabric.py check
  python polyglot/runtime/fabric.py run

Checks are independent jobs executed concurrently. Services are long-lived processes
started together, restarted by policy, and stopped together. Commands are argv arrays:
shell interpolation is deliberately disabled. Add a service only when its entrypoint
is a real executable; a language label or source file is not an entrypoint.
"""
from __future__ import annotations

import argparse
import asyncio
import json
import os
from pathlib import Path
import shutil
import sys
from typing import Any

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
DEFAULT_MANIFEST = HERE / "runtime.manifest.v1.json"
SCHEMA = "ivhs.polyglot-runtime-fabric.v1"
RESTART_POLICIES = {"never", "on-failure", "always"}


def read_json(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise ValueError(f"missing file: {path}") from exc
    except json.JSONDecodeError as exc:
        raise ValueError(f"invalid JSON in {path}: {exc}") from exc
    if not isinstance(value, dict):
        raise ValueError(f"{path} must contain a JSON object")
    return value


def load_manifest(path: Path) -> dict[str, Any]:
    data = read_json(path)
    if data.get("schema") != SCHEMA:
        raise ValueError(f"schema must be {SCHEMA}")
    if not isinstance(data.get("repository"), str) or not data["repository"].strip():
        raise ValueError("repository must be a non-empty string")
    for key in ("checks", "services"):
        if not isinstance(data.get(key, []), list):
            raise ValueError(f"{key} must be an array")
    if not isinstance(data.get("policy", {}), dict):
        raise ValueError("policy must be an object")

    seen: set[str] = set()
    for kind in ("checks", "services"):
        for item in data.get(kind, []):
            if not isinstance(item, dict):
                raise ValueError(f"each {kind} entry must be an object")
            item_id = item.get("id")
            if not isinstance(item_id, str) or not item_id.strip():
                raise ValueError(f"every {kind} entry needs a non-empty id")
            if item_id in seen:
                raise ValueError(f"duplicate task/service id: {item_id}")
            seen.add(item_id)
            if kind == "checks":
                steps = item.get("steps")
                if not isinstance(steps, list) or not steps:
                    raise ValueError(f"check {item_id} needs a non-empty steps array")
                for step in steps:
                    _validate_argv(step, item_id)
            else:
                _validate_argv(item.get("command"), item_id)
                if item.get("restart", data.get("policy", {}).get("default_restart", "on-failure")) not in RESTART_POLICIES:
                    raise ValueError(f"service {item_id} has an invalid restart policy")
            cwd = item.get("cwd", ".")
            if not isinstance(cwd, str) or not (ROOT / cwd).resolve().is_dir():
                raise ValueError(f"{item_id} has a missing or invalid cwd: {cwd!r}")
            env = item.get("env", {})
            if not isinstance(env, dict) or not all(isinstance(k, str) and isinstance(v, str) for k, v in env.items()):
                raise ValueError(f"{item_id} env must be a string-to-string object")

    portfolio = data.get("language_portfolio_path")
    if portfolio is not None:
        if not isinstance(portfolio, str) or not (ROOT / portfolio).is_file():
            raise ValueError(f"language portfolio file does not exist: {portfolio!r}")
        profile = read_json(ROOT / portfolio)
        if not isinstance(profile.get("surfaces", []), list):
            raise ValueError("language portfolio surfaces must be an array")
    surfaces = data.get("language_surfaces", [])
    if not isinstance(surfaces, list):
        raise ValueError("language_surfaces must be an array")
    return data


def _validate_argv(argv: Any, item_id: str) -> None:
    if not isinstance(argv, list) or not argv or not all(isinstance(part, str) and part for part in argv):
        raise ValueError(f"{item_id} command must be a non-empty string array")


def _surfaces(data: dict[str, Any]) -> list[dict[str, Any]]:
    inline = data.get("language_surfaces")
    if inline:
        return inline
    rel = data.get("language_portfolio_path")
    if rel:
        profile = read_json(ROOT / rel)
        return [item for item in profile.get("surfaces", []) if isinstance(item, dict)]
    return []


def _runtime_candidates(language: str) -> list[str]:
    value = language.lower()
    if "c++" in value or "cpp" in value:
        return ["c++", "clang++", "g++"]
    if value.startswith("c11") or value == "c" or "c17" in value:
        return ["cc", "clang", "gcc"]
    if "python" in value:
        return [sys.executable]
    if "rust" in value:
        return ["cargo"]
    if "go" in value:
        return ["go"]
    if "typescript" in value or "javascript" in value or "node" in value:
        return ["node", "npm"]
    if "bash" in value or "shell" in value:
        return ["bash", "sh"]
    if "php" in value:
        return ["php"]
    if "lua" in value:
        return ["lua"]
    if "erlang" in value:
        return ["erl"]
    if "sql" in value:
        return ["sqlite3"]
    if "c#" in value or "dotnet" in value:
        return ["dotnet"]
    if "kotlin" in value:
        return ["kotlinc"]
    if "swift" in value:
        return ["swift"]
    if "haskell" in value:
        return ["ghc", "runghc"]
    if "zig" in value:
        return ["zig"]
    if "java" in value:
        return ["java", "javac"]
    return []


def doctor(data: dict[str, Any]) -> int:
    surfaces = _surfaces(data)
    print(f"Polyglot Runtime Fabric — {data['repository']}")
    print(f"Declared language surfaces: {len(surfaces)}")
    for surface in surfaces:
        language = str(surface.get("language", surface.get("id", "unknown")))
        candidates = _runtime_candidates(language)
        found = next((name for name in candidates if shutil.which(name)), None)
        if found:
            state = f"runtime found: {found}"
        elif candidates:
            state = f"runtime not on PATH (checked: {', '.join(candidates)})"
        else:
            state = "contract/specification surface; no standalone runtime probe"
        print(f"  - {language}: {state}")
    print(f"Configured checks: {len(data.get('checks', []))}")
    print(f"Configured long-running services: {len(data.get('services', []))}")
    print("Runtime discovery is informational; it does not claim compiler or adapter conformance.")
    return 0


def _task_env(item: dict[str, Any]) -> dict[str, str]:
    env = os.environ.copy()
    env.update(item.get("env", {}))
    return env


async def _run_check(item: dict[str, Any], semaphore: asyncio.Semaphore) -> bool:
    async with semaphore:
        item_id = item["id"]
        cwd = (ROOT / item.get("cwd", ".")).resolve()
        print(f"[{item_id}] started", flush=True)
        for index, argv in enumerate(item["steps"], start=1):
            print(f"[{item_id}] step {index}: {' '.join(argv)}", flush=True)
            try:
                process = await asyncio.create_subprocess_exec(
                    *argv,
                    cwd=str(cwd),
                    env=_task_env(item),
                    stdout=asyncio.subprocess.PIPE,
                    stderr=asyncio.subprocess.STDOUT,
                )
                timeout = item.get("timeout_seconds")
                if timeout is None:
                    output, _ = await process.communicate()
                else:
                    output, _ = await asyncio.wait_for(process.communicate(), timeout=float(timeout))
            except FileNotFoundError:
                print(f"[{item_id}] executable not found: {argv[0]}", flush=True)
                return False
            except asyncio.TimeoutError:
                process.kill()
                output, _ = await process.communicate()
                _print_output(item_id, output)
                print(f"[{item_id}] timed out", flush=True)
                return False
            _print_output(item_id, output)
            if process.returncode != 0:
                print(f"[{item_id}] failed with exit code {process.returncode}", flush=True)
                return False
        print(f"[{item_id}] passed", flush=True)
        return True


def _print_output(prefix: str, output: bytes) -> None:
    text = output.decode("utf-8", errors="replace").rstrip()
    if text:
        for line in text.splitlines():
            print(f"[{prefix}] {line}", flush=True)


async def run_checks(data: dict[str, Any]) -> int:
    checks = [item for item in data.get("checks", []) if item.get("enabled", True)]
    if not checks:
        print("No checks configured.")
        return 0
    limit = int(data.get("policy", {}).get("max_parallel_checks", 8))
    if limit < 1:
        raise ValueError("max_parallel_checks must be at least 1")
    semaphore = asyncio.Semaphore(limit)
    results = await asyncio.gather(*(_run_check(item, semaphore) for item in checks))
    passed = sum(results)
    print(f"Parallel check result: {passed}/{len(results)} passed")
    return 0 if all(results) else 1


async def _stream_service_output(service_id: str, reader: asyncio.StreamReader) -> None:
    while True:
        line = await reader.readline()
        if not line:
            break
        print(f"[{service_id}] {line.decode('utf-8', errors='replace').rstrip()}", flush=True)


async def _supervise_service(
    item: dict[str, Any],
    stop_event: asyncio.Event,
    active: dict[str, asyncio.subprocess.Process],
    default_policy: dict[str, Any],
) -> None:
    service_id = item["id"]
    restart = item.get("restart", default_policy.get("default_restart", "on-failure"))
    max_restarts = int(item.get("max_restarts", default_policy.get("max_restarts", 3)))
    delay = float(item.get("restart_delay_seconds", default_policy.get("restart_delay_seconds", 1.0)))
    attempts = 0
    cwd = (ROOT / item.get("cwd", ".")).resolve()
    while not stop_event.is_set():
        try:
            process = await asyncio.create_subprocess_exec(
                *item["command"],
                cwd=str(cwd),
                env=_task_env(item),
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.STDOUT,
            )
        except FileNotFoundError:
            print(f"[{service_id}] executable not found: {item['command'][0]}", flush=True)
            return
        active[service_id] = process
        print(f"[{service_id}] started pid={process.pid}", flush=True)
        output_task = asyncio.create_task(_stream_service_output(service_id, process.stdout))
        try:
            code = await process.wait()
            await output_task
        except asyncio.CancelledError:
            if process.returncode is None:
                process.terminate()
                try:
                    await asyncio.wait_for(process.wait(), timeout=3.0)
                except asyncio.TimeoutError:
                    process.kill()
                    await process.wait()
            output_task.cancel()
            raise
        finally:
            active.pop(service_id, None)

        should_restart = restart == "always" or (restart == "on-failure" and code != 0)
        if not should_restart or attempts >= max_restarts:
            print(f"[{service_id}] stopped exit={code} restarts={attempts}", flush=True)
            return
        attempts += 1
        print(f"[{service_id}] restarting {attempts}/{max_restarts} in {delay:g}s", flush=True)
        try:
            await asyncio.wait_for(stop_event.wait(), timeout=delay)
        except asyncio.TimeoutError:
            pass


async def _stop_active(active: dict[str, asyncio.subprocess.Process]) -> None:
    processes = [process for process in active.values() if process.returncode is None]
    for process in processes:
        try:
            process.terminate()
        except ProcessLookupError:
            pass
    for process in processes:
        try:
            await asyncio.wait_for(process.wait(), timeout=3.0)
        except asyncio.TimeoutError:
            process.kill()
            await process.wait()


async def run_services(data: dict[str, Any]) -> int:
    services = [item for item in data.get("services", []) if item.get("enabled", True)]
    if not services:
        print("No long-running services configured. Add verified service entrypoints to services before using run.")
        return 0
    stop_event = asyncio.Event()
    active: dict[str, asyncio.subprocess.Process] = {}
    tasks = [asyncio.create_task(_supervise_service(item, stop_event, active, data.get("policy", {}))) for item in services]
    print(f"Starting {len(tasks)} polyglot services concurrently. Press Ctrl+C to stop the group.", flush=True)
    try:
        await asyncio.gather(*tasks)
    except asyncio.CancelledError:
        stop_event.set()
        await _stop_active(active)
        await asyncio.gather(*tasks, return_exceptions=True)
        raise
    return 0


async def self_test() -> int:
    command = [sys.executable, "-c", "import time; time.sleep(0.15); print('parallel-probe-ok')"]
    probe = {
        "policy": {"max_parallel_checks": 2},
        "checks": [
            {"id": "probe-python-a", "steps": [command]},
            {"id": "probe-python-b", "steps": [command]},
        ],
    }
    result = await run_checks(probe)
    if result == 0:
        print("Supervisor self-test passed.")
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description="Polyglot Runtime Fabric")
    parser.add_argument("command", choices=("validate", "doctor", "check", "run", "self-test"))
    parser.add_argument("--manifest", type=Path, default=DEFAULT_MANIFEST)
    args = parser.parse_args()
    try:
        if args.command == "self-test":
            return asyncio.run(self_test())
        data = load_manifest(args.manifest)
        if args.command == "validate":
            print(f"Valid manifest: {data['repository']} ({len(data.get('checks', []))} checks, {len(data.get('services', []))} services)")
            return 0
        if args.command == "doctor":
            return doctor(data)
        if args.command == "check":
            return asyncio.run(run_checks(data))
        return asyncio.run(run_services(data))
    except (ValueError, OSError) as exc:
        print(f"polyglot-fabric: {exc}", file=sys.stderr)
        return 2
    except KeyboardInterrupt:
        print("\nPolyglot Runtime Fabric stopped.", file=sys.stderr)
        return 130


if __name__ == "__main__":
    raise SystemExit(main())
