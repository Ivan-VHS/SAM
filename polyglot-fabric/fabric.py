#!/usr/bin/env python3
"""VHS Polyglot Live Fabric: dependency-aware, parallel multi-language cells."""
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
import tempfile
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
MANIFEST_PATH = ROOT / "polyglot-fabric" / "manifest.v1.json"
CELL_OPEN = re.compile(r"^\s*%%\[cell\s+(.+?)\]\s*$")
CELL_END = "%%[end]"
ID_RE = re.compile(r"^[A-Za-z0-9_.-]{1,64}$")
RESULT_PREFIX = "@@POLYGLOT_RESULT "

ALIASES = {
    "py": "python", "js": "javascript", "node": "javascript",
    "ts": "typescript", "c++": "cpp", "c#": "csharp",
    "asm": "x86_64-asm", "rpr": "reaper",
}
EXTENSIONS = {
    "python": ".py", "javascript": ".js", "typescript": ".ts",
    "bash": ".sh", "ruby": ".rb", "lua": ".lua", "php": ".php",
    "go": ".go", "rust": ".rs", "c": ".c", "cpp": ".cpp",
    "csharp": ".cs", "java": ".java", "zig": ".zig", "odin": ".odin",
    "dart": ".dart", "reaper": ".rpr", "pytyliki": ".pyty",
    "qml": ".qml", "glsl": ".vert", "x86_64-asm": ".asm",
    "ada": ".adb", "spark": ".adb",
}

DEFAULT_RUNTIMES: dict[str, dict[str, Any]] = {
    "python": {"probe": "python", "steps": [["python", "{file}"]]},
    "javascript": {"probe": "node", "steps": [["node", "{file}"]]},
    "typescript": {"probe": "tsx", "steps": [["tsx", "{file}"]]},
    "bash": {"probe": "bash", "steps": [["bash", "{file}"]]},
    "ruby": {"probe": "ruby", "steps": [["ruby", "{file}"]]},
    "lua": {"probe": "lua", "steps": [["lua", "{file}"]]},
    "php": {"probe": "php", "steps": [["php", "{file}"]]},
    "go": {"probe": "go", "steps": [["go", "run", "{file}"]]},
    "rust": {
        "probe": "rustc",
        "steps": [
            ["rustc", "--edition=2021", "-D", "warnings", "{file}", "-o", "{program}"],
            ["{program}"],
        ],
    },
    "c": {
        "probe": "cc",
        "steps": [
            ["cc", "-std=c11", "-Wall", "-Wextra", "-Werror", "{file}", "-o", "{program}"],
            ["{program}"],
        ],
    },
    "cpp": {
        "probe": "c++",
        "steps": [
            ["c++", "-std=c++20", "-Wall", "-Wextra", "-Werror", "{file}", "-o", "{program}"],
            ["{program}"],
        ],
    },
    "csharp": {
        "probe": "dotnet", "prepare": "csharp",
        "steps": [["dotnet", "run", "--project", "{workspace}/app.csproj", "--verbosity", "quiet"]],
    },
    "java": {"probe": "java", "steps": [["java", "{file}"]]},
    "zig": {"probe": "zig", "steps": [["zig", "run", "{file}"]]},
    "odin": {"probe": "odin", "steps": [["odin", "run", "{file}", "-file"]]},
    "dart": {"probe": "dart", "steps": [["dart", "run", "{file}"]]},
    "reaper": {"probe": "reaper", "steps": [["reaper", "run", "{file}"]]},
    "pytyliki": {"probe": "pytyliki", "steps": [["pytyliki", "run", "{file}"]]},
    "qml": {"probe": "qmlscene", "steps": [["qmlscene", "-platform", "offscreen", "{file}"]]},
    "glsl": {"probe": "glslangValidator", "steps": [["glslangValidator", "-V", "{file}", "-o", "{program}.spv"]]},
    "x86_64-asm": {"probe": "nasm", "steps": [["nasm", "-f", "elf64", "{file}", "-o", "{program}.o"]]},
    "ada": {
        "probe": "gnatmake",
        "steps": [["gnatmake", "-q", "-o", "{program}", "{file}"], ["{program}"]],
    },
    "spark": {"probe": "gnatprove", "steps": [["gnatprove", "--mode=prove", "{file}"]]},
}


@dataclass(frozen=True)
class Cell:
    cell_id: str
    language: str
    needs: tuple[str, ...]
    source: str
    timeout: int | None = None


def load_manifest(path: Path = MANIFEST_PATH) -> dict[str, Any]:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise ValueError(f"manifest not found: {path}") from exc
    except json.JSONDecodeError as exc:
        raise ValueError(f"invalid manifest JSON: {exc}") from exc
    if data.get("schema") != "vhs.polyglot-fabric.v1":
        raise ValueError("unsupported or missing manifest schema")
    data.setdefault("execution", {})
    data.setdefault("runtimes", {})
    return data


def runtime_registry(manifest: dict[str, Any]) -> dict[str, dict[str, Any]]:
    registry = {key: dict(value) for key, value in DEFAULT_RUNTIMES.items()}
    for language, override in manifest.get("runtimes", {}).items():
        language_id = ALIASES.get(language.lower(), language.lower())
        if not isinstance(override, dict) or not isinstance(override.get("steps"), list):
            raise ValueError(f"runtime override for {language!r} must contain a steps array")
        registry[language_id] = {**registry.get(language_id, {}), **override}
    return registry


def parse_cells(source: str, runtimes: dict[str, Any]) -> list[Cell]:
    cells: list[Cell] = []
    current: dict[str, Any] | None = None
    body: list[str] = []
    for number, line in enumerate(source.splitlines(), start=1):
        opening = CELL_OPEN.match(line)
        if opening:
            if current is not None:
                raise ValueError(f"line {number}: nested cell declarations are not allowed")
            attrs: dict[str, str] = {}
            try:
                tokens = shlex.split(opening.group(1))
            except ValueError as exc:
                raise ValueError(f"line {number}: malformed cell header: {exc}") from exc
            for token in tokens:
                if "=" not in token:
                    raise ValueError(f"line {number}: expected key=value, got {token!r}")
                key, value = token.split("=", 1)
                if key in attrs:
                    raise ValueError(f"line {number}: duplicate attribute {key!r}")
                attrs[key] = value
            cell_id = attrs.get("id", "")
            raw_language = attrs.get("lang", "").lower()
            language = ALIASES.get(raw_language, raw_language)
            if not ID_RE.fullmatch(cell_id):
                raise ValueError(f"line {number}: invalid or missing cell id")
            if language not in runtimes or language not in EXTENSIONS:
                raise ValueError(f"line {number}: unsupported language {language!r}")
            needs_text = attrs.get("needs", "").strip()
            needs = tuple(item for item in needs_text.split(",") if item and item != "-")
            timeout = int(attrs["timeout"]) if "timeout" in attrs else None
            if timeout is not None and timeout < 1:
                raise ValueError(f"line {number}: timeout must be a positive integer")
            current = {"id": cell_id, "language": language, "needs": needs, "timeout": timeout}
            body = []
            continue
        if line.strip() == CELL_END:
            if current is None:
                raise ValueError(f"line {number}: cell terminator without an open cell")
            cells.append(Cell(
                cell_id=current["id"], language=current["language"],
                needs=current["needs"], source="\n".join(body) + "\n",
                timeout=current["timeout"],
            ))
            current = None
            body = []
            continue
        if current is not None:
            body.append(line)
        elif line.strip() and not line.lstrip().startswith("#"):
            raise ValueError(f"line {number}: content outside a cell; use a comment or %%[cell ...]")
    if current is not None:
        raise ValueError("file ended before %%[end]")
    if not cells:
        raise ValueError("no language cells found")
    return cells


def validate_graph(cells: list[Cell]) -> list[str]:
    by_id = {cell.cell_id: cell for cell in cells}
    if len(by_id) != len(cells):
        raise ValueError("duplicate cell id")
    for cell in cells:
        for dependency in cell.needs:
            if dependency not in by_id:
                raise ValueError(f"cell {cell.cell_id!r} depends on missing cell {dependency!r}")
            if dependency == cell.cell_id:
                raise ValueError(f"cell {cell.cell_id!r} cannot depend on itself")
    remaining = {cell.cell_id: set(cell.needs) for cell in cells}
    ordered: list[str] = []
    while remaining:
        ready = sorted(cell_id for cell_id, deps in remaining.items() if not deps)
        if not ready:
            raise ValueError("dependency cycle detected among: " + ", ".join(sorted(remaining)))
        for cell_id in ready:
            ordered.append(cell_id)
            remaining.pop(cell_id)
        for deps in remaining.values():
            deps.difference_update(ready)
    return ordered


def _safe_env_id(value: str) -> str:
    return re.sub(r"[^A-Za-z0-9]", "_", value).upper()


def _prepare_cell(cell: Cell, workspace: Path, source_path: Path) -> Path:
    if cell.language == "csharp":
        (workspace / "Program.cs").write_text(cell.source, encoding="utf-8")
        (workspace / "app.csproj").write_text(
            "<Project Sdk=\"Microsoft.NET.Sdk\">"
            "<PropertyGroup><OutputType>Exe</OutputType><TargetFramework>net8.0</TargetFramework>"
            "<ImplicitUsings>enable</ImplicitUsings><Nullable>enable</Nullable>"
            "</PropertyGroup></Project>",
            encoding="utf-8",
        )
        return workspace / "Program.cs"
    source_path.write_text(cell.source, encoding="utf-8")
    return source_path


def _load_exports(result_path: Path, stdout: str) -> dict[str, Any]:
    payload: Any = None
    if result_path.exists():
        payload = json.loads(result_path.read_text(encoding="utf-8"))
    else:
        for line in stdout.splitlines():
            if line.startswith(RESULT_PREFIX):
                payload = json.loads(line[len(RESULT_PREFIX):])
    if payload is None:
        return {}
    if not isinstance(payload, dict):
        raise ValueError("cell result must be a JSON object")
    exports = payload.get("exports", payload)
    if not isinstance(exports, dict):
        raise ValueError("cell exports must be a JSON object")
    return exports


def run_cell(
    cell: Cell, registry: dict[str, dict[str, Any]],
    dependencies: dict[str, dict[str, Any]], root: Path,
    max_timeout: int, workspace_root: Path,
) -> dict[str, Any]:
    started = time.monotonic()
    runtime = registry[cell.language]
    probe = str(runtime.get("probe") or runtime.get("steps", [[""]])[0][0])
    if shutil.which(probe) is None:
        return {
            "cell": cell.cell_id, "language": cell.language, "status": "unavailable",
            "reason": f"runtime executable not found: {probe}", "duration_seconds": 0.0,
        }
    workspace = workspace_root / cell.cell_id
    workspace.mkdir(parents=True, exist_ok=True)
    source_path = workspace / ("source" + EXTENSIONS[cell.language])
    source_path = _prepare_cell(cell, workspace, source_path)
    program = workspace / ("program.exe" if os.name == "nt" else "program")
    timeout = min(cell.timeout or max_timeout, max_timeout)
    env = os.environ.copy()
    env.update({
        "POLYGLOT_ROOT": str(root),
        "POLYGLOT_WORKSPACE": str(workspace),
        "POLYGLOT_CELL_ID": cell.cell_id,
        "POLYGLOT_LANGUAGE": cell.language,
        "POLYGLOT_DEPENDENCIES_JSON": json.dumps(dependencies, ensure_ascii=False),
        "POLYGLOT_RESULT_FILE": str(workspace / "result.json"),
    })
    for dep_id, dep_result in dependencies.items():
        env[f"POLYGLOT_DEPENDENCY_{_safe_env_id(dep_id)}_JSON"] = json.dumps(
            dep_result, ensure_ascii=False
        )
    context = {
        "root": str(root), "workspace": str(workspace),
        "file": str(source_path), "program": str(program),
        "cell": cell.cell_id, "language": cell.language,
    }
    combined_stdout: list[str] = []
    combined_stderr: list[str] = []
    exit_code = 0
    for step in runtime["steps"]:
        command = [str(part).format_map(context) for part in step]
        try:
            completed = subprocess.run(
                command, cwd=workspace, env=env, shell=False,
                capture_output=True, text=True, encoding="utf-8", errors="replace",
                timeout=timeout, check=False,
            )
        except subprocess.TimeoutExpired:
            return {
                "cell": cell.cell_id, "language": cell.language, "status": "failed",
                "reason": f"timed out after {timeout}s",
                "duration_seconds": round(time.monotonic() - started, 3),
                "stdout": "\n".join(combined_stdout), "stderr": "\n".join(combined_stderr),
            }
        except OSError as exc:
            return {
                "cell": cell.cell_id, "language": cell.language, "status": "failed",
                "reason": str(exc), "duration_seconds": round(time.monotonic() - started, 3),
            }
        combined_stdout.append(completed.stdout)
        combined_stderr.append(completed.stderr)
        exit_code = completed.returncode
        if exit_code != 0:
            break
    stdout = "".join(combined_stdout)
    stderr = "".join(combined_stderr)
    if exit_code != 0:
        return {
            "cell": cell.cell_id, "language": cell.language, "status": "failed",
            "exit_code": exit_code, "duration_seconds": round(time.monotonic() - started, 3),
            "stdout": stdout, "stderr": stderr,
        }
    try:
        exports = _load_exports(workspace / "result.json", stdout)
    except (json.JSONDecodeError, OSError, ValueError) as exc:
        return {
            "cell": cell.cell_id, "language": cell.language, "status": "failed",
            "reason": f"invalid cell result: {exc}", "exit_code": exit_code,
            "duration_seconds": round(time.monotonic() - started, 3),
            "stdout": stdout, "stderr": stderr,
        }
    return {
        "cell": cell.cell_id, "language": cell.language, "status": "success",
        "exit_code": exit_code, "duration_seconds": round(time.monotonic() - started, 3),
        "exports": exports, "stdout": stdout, "stderr": stderr,
    }


def execute_cells(
    cells: list[Cell], registry: dict[str, dict[str, Any]], root: Path,
    max_workers: int, max_timeout: int,
) -> dict[str, dict[str, Any]]:
    validate_graph(cells)
    results: dict[str, dict[str, Any]] = {}
    pending = {cell.cell_id: cell for cell in cells}
    running: dict[concurrent.futures.Future[dict[str, Any]], str] = {}
    with tempfile.TemporaryDirectory(prefix="vhs-polyglot-fabric-") as temporary:
        workspace_root = Path(temporary)
        with concurrent.futures.ThreadPoolExecutor(max_workers=max_workers) as pool:
            while pending or running:
                for cell_id in list(pending):
                    cell = pending[cell_id]
                    failed = [
                        dep for dep in cell.needs
                        if dep in results and results[dep]["status"] != "success"
                    ]
                    if failed:
                        results[cell_id] = {
                            "cell": cell_id, "language": cell.language, "status": "skipped",
                            "reason": "dependency did not succeed: " + ", ".join(failed),
                            "duration_seconds": 0.0,
                        }
                        pending.pop(cell_id)
                slots = max_workers - len(running)
                ready = [
                    cell for cell in pending.values()
                    if all(dep in results and results[dep]["status"] == "success" for dep in cell.needs)
                ]
                for cell in ready[:max(0, slots)]:
                    deps = {dep: results[dep].get("exports", {}) for dep in cell.needs}
                    future = pool.submit(
                        run_cell, cell, registry, deps, root, max_timeout, workspace_root
                    )
                    running[future] = cell.cell_id
                    pending.pop(cell.cell_id)
                if running:
                    done, _ = concurrent.futures.wait(
                        running, return_when=concurrent.futures.FIRST_COMPLETED
                    )
                    for future in done:
                        cell_id = running.pop(future)
                        try:
                            results[cell_id] = future.result()
                        except Exception as exc:
                            results[cell_id] = {
                                "cell": cell_id, "status": "failed",
                                "reason": f"internal runner error: {exc}", "duration_seconds": 0.0,
                            }
                elif pending:
                    raise ValueError("scheduler stalled; dependency graph is not executable")
    return results


def command_doctor(manifest: dict[str, Any], required: list[str]) -> int:
    registry = runtime_registry(manifest)
    rows = []
    missing_required = []
    for language, config in sorted(registry.items()):
        probe = str(config.get("probe") or config.get("steps", [[""]])[0][0])
        available = shutil.which(probe) is not None
        rows.append({"language": language, "probe": probe, "available": available})
        if language in required and not available:
            missing_required.append(language)
    print(json.dumps({"runtimes": rows, "missing_required": missing_required}, indent=2))
    return 1 if missing_required else 0


def command_self_test() -> int:
    runtimes = runtime_registry({"runtimes": {}})
    sample = (
        "# mixed test\n"
        "%%[cell id=alpha lang=python]\nprint('a')\n%%[end]\n"
        "%%[cell id=beta lang=javascript needs=alpha]\nconsole.log('b')\n%%[end]\n"
    )
    cells = parse_cells(sample, runtimes)
    if validate_graph(cells) != ["alpha", "beta"]:
        raise ValueError("dependency ordering self-test failed")
    cyclic = [
        Cell("one", "python", ("two",), "pass"),
        Cell("two", "python", ("one",), "pass"),
    ]
    try:
        validate_graph(cyclic)
    except ValueError:
        pass
    else:
        raise ValueError("cycle detection self-test failed")
    print("Polyglot Live Fabric self-test: PASS")
    print("Parser, language routing and dependency-cycle guard are operational.")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="VHS Polyglot Live Fabric")
    sub = parser.add_subparsers(dest="action", required=True)
    sub.add_parser("self-test", help="test parser and scheduler invariants")
    doctor = sub.add_parser("doctor", help="discover installed language runtimes")
    doctor.add_argument("--require", default="", help="comma-separated required runtime IDs")
    validate = sub.add_parser("validate", help="validate a mixed-language .pgl file")
    validate.add_argument("file")
    run = sub.add_parser("run", help="run cells with dependency-aware parallelism")
    run.add_argument("file")
    run.add_argument("--jobs", type=int, default=0)
    run.add_argument("--manifest", default=str(MANIFEST_PATH))
    args = parser.parse_args()

    if args.action == "self-test":
        return command_self_test()
    if args.action == "doctor":
        return command_doctor(load_manifest(), [x.strip() for x in args.require.split(",") if x.strip()])
    if args.action in {"validate", "run"}:
        manifest = load_manifest(Path(getattr(args, "manifest", MANIFEST_PATH)))
        registry = runtime_registry(manifest)
        file_path = Path(args.file)
        if not file_path.is_absolute():
            file_path = (Path.cwd() / file_path).resolve()
        try:
            cells = parse_cells(file_path.read_text(encoding="utf-8"), registry)
            order = validate_graph(cells)
        except (OSError, ValueError) as exc:
            print(f"ERROR: {exc}", file=sys.stderr)
            return 2
        if args.action == "validate":
            print(f"Validated {len(cells)} cells; dependency order: {' -> '.join(order)}")
            return 0
        policy = manifest.get("execution", {})
        max_timeout = int(policy.get("max_timeout_seconds", 300))
        default_jobs = min(32, max(1, os.cpu_count() or 1))
        max_workers = max(1, min(args.jobs if args.jobs > 0 else default_jobs, 32))
        try:
            results = execute_cells(cells, registry, ROOT, max_workers, max_timeout)
        except ValueError as exc:
            print(f"ERROR: {exc}", file=sys.stderr)
            return 2
        for cell in cells:
            result = results[cell.cell_id]
            print(f"[{result['status'].upper():9}] {cell.cell_id} ({cell.language}) "
                  f"{result.get('duration_seconds', 0):.3f}s")
            if result.get("stdout"):
                print(result["stdout"].rstrip())
            if result.get("stderr"):
                print(result["stderr"].rstrip(), file=sys.stderr)
            if result.get("reason"):
                print("  " + result["reason"])
        counts = {
            status: sum(1 for item in results.values() if item["status"] == status)
            for status in ("success", "failed", "unavailable", "skipped")
        }
        print("Summary: " + ", ".join(f"{key}={value}" for key, value in counts.items()))
        return 0 if counts["failed"] == counts["unavailable"] == counts["skipped"] == 0 else 1
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
