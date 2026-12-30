#!/usr/bin/env python3
"""PolyWeave: explicit, process-isolated concurrent polyglot task runner."""
from __future__ import annotations

import argparse
import concurrent.futures
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

HEADER = "#!polyweave/v1"
MODULE_RE = re.compile(r"^@module\s+([A-Za-z][A-Za-z0-9_.-]*)\s+([A-Za-z][A-Za-z0-9_.+-]*)(?:\s+(.*))?$")
PLACEHOLDER_RE = re.compile(r"\{([a-z_]+)\}")
ID_RE = re.compile(r"^[A-Za-z][A-Za-z0-9_.-]*$")


class PolyWeaveError(ValueError):
    """Invalid project configuration or source file."""


def topological_layers(modules: list[dict[str, Any]]) -> list[list[str]]:
    pending = {item["id"]: set(item["depends_on"]) for item in modules}
    layers: list[list[str]] = []
    completed: set[str] = set()
    while pending:
        ready = sorted(key for key, deps in pending.items() if deps <= completed)
        if not ready:
            raise PolyWeaveError("dependency cycle detected among: " + ", ".join(sorted(pending)))
        layers.append(ready)
        completed.update(ready)
        for key in ready:
            pending.pop(key)
    return layers


def parse_source(source: str) -> list[dict[str, Any]]:
    lines = source.splitlines()
    if not lines or lines[0].strip() != HEADER:
        raise PolyWeaveError(f"source must start with {HEADER}")

    modules: list[dict[str, Any]] = []
    current: dict[str, Any] | None = None
    for number, line in enumerate(lines[1:], start=2):
        if line == "@end":
            if current is None:
                raise PolyWeaveError(f"line {number}: unexpected @end")
            current["source"] = "\n".join(current.pop("_lines")).rstrip() + "\n"
            if not current["source"].strip():
                raise PolyWeaveError(f"line {number}: module {current['id']} is empty")
            modules.append(current)
            current = None
            continue

        match = MODULE_RE.match(line)
        if match:
            if current is not None:
                raise PolyWeaveError(f"line {number}: close module {current['id']} before opening another")
            module_id, language, raw_attrs = match.groups()
            attrs: dict[str, str] = {}
            for item in shlex.split(raw_attrs or ""):
                if "=" not in item:
                    raise PolyWeaveError(f"line {number}: expected key=value, got {item!r}")
                key, value = item.split("=", 1)
                if key not in {"after", "timeout"} or key in attrs:
                    raise PolyWeaveError(f"line {number}: unsupported or duplicate attribute {key!r}")
                attrs[key] = value
            try:
                timeout = float(attrs.get("timeout", "60"))
            except ValueError as exc:
                raise PolyWeaveError(f"line {number}: timeout must be numeric") from exc
            if module_id in {".", ".."} or ".." in module_id.split(".") or not ID_RE.fullmatch(module_id) or not (0 < timeout <= 3600):
                raise PolyWeaveError(f"line {number}: invalid module id or timeout")
            current = {
                "id": module_id,
                "language": language.lower(),
                "depends_on": [part for part in attrs.get("after", "").split(",") if part],
                "timeout": timeout,
                "_lines": [],
            }
            continue

        if current is None:
            if line.strip():
                raise PolyWeaveError(f"line {number}: content outside a module")
        else:
            current["_lines"].append(line[1:] if line.startswith("@@") else line)

    if current is not None:
        raise PolyWeaveError(f"module {current['id']} is missing @end")
    if not modules:
        raise PolyWeaveError("source contains no modules")

    seen: set[str] = set()
    for module in modules:
        if module["id"] in seen:
            raise PolyWeaveError(f"duplicate module id {module['id']!r}")
        seen.add(module["id"])
    for module in modules:
        for dependency in module["depends_on"]:
            if dependency not in seen or dependency == module["id"]:
                raise PolyWeaveError(f"module {module['id']} has invalid dependency {dependency!r}")
    topological_layers(modules)
    return modules


def load_project(path: Path) -> dict[str, Any]:
    try:
        project = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise PolyWeaveError(f"project manifest not found: {path}") from exc
    except json.JSONDecodeError as exc:
        raise PolyWeaveError(f"invalid project manifest: {exc}") from exc
    if project.get("schema") != "vhs.polyweave.project.v1":
        raise PolyWeaveError("unsupported project schema")
    if not isinstance(project.get("adapters"), dict):
        raise PolyWeaveError("project.adapters must be an object")
    return project


def _expand(command: list[str], values: dict[str, str]) -> list[str]:
    output = []
    for token in command:
        def replace(match: re.Match[str]) -> str:
            key = match.group(1)
            if key not in values:
                raise PolyWeaveError(f"unknown command placeholder {{{key}}}")
            return values[key]
        output.append(PLACEHOLDER_RE.sub(replace, str(token)))
    return output


def _execute(command: list[str], cwd: Path, env: dict[str, str], timeout: float, label: str) -> subprocess.CompletedProcess[str]:
    if not command:
        raise PolyWeaveError(f"{label}: command is empty")
    try:
        result = subprocess.run(
            command, cwd=cwd, env=env, text=True,
            stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            timeout=timeout, check=False, shell=False,
        )
    except FileNotFoundError as exc:
        raise PolyWeaveError(f"{label}: executable not found: {command[0]}") from exc
    except subprocess.TimeoutExpired as exc:
        raise PolyWeaveError(f"{label}: timed out after {timeout:g}s") from exc
    if result.returncode:
        detail = (result.stderr or result.stdout).strip()
        raise PolyWeaveError(f"{label}: exit {result.returncode}" + (f"\n{detail[-2500:]}" if detail else ""))
    return result


def validate(project: dict[str, Any], source_path: Path) -> list[dict[str, Any]]:
    try:
        modules = parse_source(source_path.read_text(encoding="utf-8"))
    except OSError as exc:
        raise PolyWeaveError(f"cannot read source: {exc}") from exc
    for module in modules:
        adapter = project["adapters"].get(module["language"])
        if not isinstance(adapter, dict):
            raise PolyWeaveError(f"module {module['id']} uses unregistered language {module['language']!r}")
        for field in ("run", "extension"):
            if field not in adapter:
                raise PolyWeaveError(f"adapter {module['language']} is missing {field}")
        if not isinstance(adapter["run"], list) or not adapter["run"]:
            raise PolyWeaveError(f"adapter {module['language']}.run must be a command array")
        if not isinstance(adapter["extension"], str) or not adapter["extension"].startswith("."):
            raise PolyWeaveError(f"adapter {module['language']}.extension must start with a dot")
        for field in ("probe", "setup", "build"):
            if field in adapter and (not isinstance(adapter[field], list) or not adapter[field]):
                raise PolyWeaveError(f"adapter {module['language']}.{field} must be a command array")
    return modules


def doctor(project: dict[str, Any]) -> int:
    for language, adapter in sorted(project["adapters"].items()):
        probe = adapter.get("probe")
        if not probe:
            print(f"{language:14} unconfigured")
            continue
        try:
            subprocess.run(probe, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                           timeout=10, check=True, shell=False)
            print(f"{language:14} available")
        except (OSError, subprocess.SubprocessError):
            print(f"{language:14} not installed")
    return 0


def run_project(project_path: Path, source_path: Path, jobs: int | None = None, fail_fast: bool = False) -> int:
    project = load_project(project_path)
    modules = validate(project, source_path)
    root = project_path.resolve().parent.parent
    output_root = (root / project.get("execution", {}).get("output_dir", "build/polyweave")).resolve()
    if output_root != root and root not in output_root.parents:
        raise PolyWeaveError("execution.output_dir must stay inside the repository")
    output_root.mkdir(parents=True, exist_ok=True)
    max_workers = jobs or int(project.get("execution", {}).get("max_parallel", 4))
    if not 1 <= max_workers <= 64:
        raise PolyWeaveError("jobs must be between 1 and 64")

    by_id = {item["id"]: item for item in modules}
    pending, completed, failed, blocked = set(by_id), set(), set(), set()
    running: dict[concurrent.futures.Future[None], str] = {}
    stop_scheduling = False

    def execute_module(module: dict[str, Any]) -> None:
        module_id, language = module["id"], module["language"]
        adapter = project["adapters"][language]
        module_dir = (output_root / "modules" / module_id).resolve()
        if module_dir.exists():
            shutil.rmtree(module_dir)
        module_dir.mkdir(parents=True, exist_ok=True)
        source_file = (module_dir / adapter.get("source_name", "main" + adapter["extension"])).resolve()
        if module_dir not in source_file.parents:
            raise PolyWeaveError(f"unsafe source_name for {module_id}")
        binary = str(module_dir / ("module.exe" if os.name == "nt" else "module"))
        values = {"source": str(source_file), "binary": binary, "outdir": str(module_dir),
                  "workspace": str(root), "module": module_id, "stem": source_file.stem}
        env = {key: value for key, value in os.environ.items()
               if not re.search(r"(TOKEN|SECRET|PASSWORD|PRIVATE_KEY|CREDENTIAL)", key, re.IGNORECASE)}
        env.update({"POLYWEAVE_WORKSPACE": str(root), "POLYWEAVE_MODULE_ID": module_id,
                    "POLYWEAVE_LANGUAGE": language, "POLYWEAVE_OUTPUT_DIR": str(module_dir),
                    "POLYWEAVE_CONCURRENCY": str(max_workers)})
        dependency_paths = {}
        normalized_names: set[str] = set()
        for dependency in module["depends_on"]:
            dependency_dir = str(output_root / "modules" / dependency)
            dependency_paths[dependency] = dependency_dir
            normalized = re.sub(r"[^A-Za-z0-9]", "_", dependency).upper()
            if normalized in normalized_names:
                raise PolyWeaveError(f"dependency ids collide in environment mapping for {module_id}")
            normalized_names.add(normalized)
            env["POLYWEAVE_DEPENDENCY_" + normalized] = dependency_dir
        env["POLYWEAVE_DEPENDENCIES"] = json.dumps(dependency_paths, sort_keys=True)
        timeout = module["timeout"]
        if adapter.get("setup"):
            _execute(_expand(adapter["setup"], values), root, env, timeout, f"{module_id} setup")
        source_file.write_text(module["source"], encoding="utf-8")
        if adapter.get("build"):
            _execute(_expand(adapter["build"], values), root, env, timeout, f"{module_id} build")
        result = _execute(_expand(adapter["run"], values), root, env, timeout, f"{module_id} run")
        (module_dir / "stdout.log").write_text(result.stdout, encoding="utf-8")
        (module_dir / "stderr.log").write_text(result.stderr, encoding="utf-8")
        if result.stdout:
            print(f"[{module_id}]\n{result.stdout}", end="" if result.stdout.endswith("\n") else "\n")

    started = time.monotonic()
    with concurrent.futures.ThreadPoolExecutor(max_workers=max_workers) as pool:
        while pending or running:
            if stop_scheduling:
                for module_id in sorted(pending):
                    blocked.add(module_id)
                    print(f"[{module_id}] SKIPPED: fail-fast is active")
                pending.clear()
            progress = False
            for module_id in sorted(list(pending)):
                module = by_id[module_id]
                deps = set(module["depends_on"])
                if deps & (failed | blocked):
                    pending.remove(module_id)
                    blocked.add(module_id)
                    print(f"[{module_id}] BLOCKED: dependency failed")
                    progress = True
                elif deps <= completed and len(running) < max_workers:
                    pending.remove(module_id)
                    running[pool.submit(execute_module, module)] = module_id
                    progress = True
            if running:
                done, _ = concurrent.futures.wait(running, return_when=concurrent.futures.FIRST_COMPLETED)
                for future in done:
                    module_id = running.pop(future)
                    try:
                        future.result()
                        completed.add(module_id)
                        print(f"[{module_id}] PASS")
                    except Exception as exc:
                        failed.add(module_id)
                        print(f"[{module_id}] FAIL: {exc}", file=sys.stderr)
                        stop_scheduling = stop_scheduling or fail_fast
                progress = True
            if not progress and pending and not running:
                raise PolyWeaveError("scheduler stalled; dependency graph is not runnable")

    elapsed = time.monotonic() - started
    ok = not failed and not blocked
    print(f"POLYWEAVE: {'PASS' if ok else 'FAIL'} completed={len(completed)}/{len(modules)} failed={len(failed)} blocked={len(blocked)} elapsed={elapsed:.2f}s")
    return 0 if ok else 1


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="PolyWeave polyglot runtime fabric")
    parser.add_argument("--project", type=Path, default=Path(__file__).with_name("project.json"))
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("doctor", help="report installed toolchains")
    check = commands.add_parser("validate", help="validate a .pwx source file")
    check.add_argument("source", type=Path)
    run = commands.add_parser("run", help="run independent modules concurrently")
    run.add_argument("source", type=Path)
    run.add_argument("--jobs", type=int, default=None)
    run.add_argument("--fail-fast", action="store_true")
    args = parser.parse_args(argv)
    try:
        project = load_project(args.project)
        if args.command == "doctor":
            return doctor(project)
        if args.command == "validate":
            modules = validate(project, args.source)
            layers = topological_layers(modules)
            print(f"POLYWEAVE:VALID modules={len(modules)} parallel_layers={len(layers)}")
            for number, layer in enumerate(layers, 1):
                print(f"layer {number}: {', '.join(layer)}")
            return 0
        if args.command == "run":
            return run_project(args.project, args.source, args.jobs, args.fail_fast)
    except (PolyWeaveError, OSError, ValueError, json.JSONDecodeError) as exc:
        print(f"POLYWEAVE:ERROR {exc}", file=sys.stderr)
        return 2
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
