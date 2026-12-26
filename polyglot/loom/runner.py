#!/usr/bin/env python3
"""VHS Polyglot Loom: dependency-aware parallel runner for mixed-language cells.

The runner uses argv-based subprocess execution (never a shell), per-cell
working directories, bounded concurrency and explicit timeouts.
"""
from __future__ import annotations

import argparse
import asyncio
import dataclasses
import json
import os
import re
import shutil
import shlex
import sys
import time
from pathlib import Path
from typing import Any

FORMAT_VERSION = 1
CELL_MARKER = "%%cell"
END_MARKER = "%%end"
LANGUAGE_ALIASES = {
    "c": "c11", "c11": "c11",
    "c++": "cpp17", "cpp": "cpp17", "cpp17": "cpp17",
    "js": "javascript", "javascript": "javascript",
    "ts": "typescript", "typescript": "typescript",
    "cs": "csharp", "csharp": "csharp",
    "py": "python", "python": "python",
    "rs": "rust", "rust": "rust",
    "sh": "bash", "bash": "bash",
    "rpr": "reaper", "reaper": "reaper",
    "hs": "haskell", "haskell": "haskell",
}
SUPPORTED_LANGUAGES = {
    "python", "javascript", "typescript", "c11", "cpp17", "rust", "go",
    "lua", "csharp", "reaper", "bash", "java", "php", "ruby", "perl",
    "swift", "haskell",
}


class LoomError(Exception):
    pass


@dataclasses.dataclass(frozen=True)
class Cell:
    cell_id: str
    language: str
    mode: str
    needs: tuple[str, ...]
    source: str
    timeout: int = 60


def _parse_attributes(header: str) -> dict[str, str]:
    try:
        parts = shlex.split(header, posix=True)
    except ValueError as exc:
        raise LoomError(f"invalid cell header: {exc}") from exc
    attrs: dict[str, str] = {}
    for part in parts:
        if "=" not in part:
            raise LoomError(f"expected key=value in cell header, got {part!r}")
        key, value = part.split("=", 1)
        if not key or key in attrs:
            raise LoomError(f"empty or duplicate cell attribute: {key!r}")
        attrs[key] = value
    allowed = {"id", "language", "mode", "needs", "timeout"}
    unknown = sorted(set(attrs) - allowed)
    if unknown:
        raise LoomError(f"unknown cell attributes: {', '.join(unknown)}")
    return attrs


def parse_source(text: str, origin: str = "<memory>") -> list[Cell]:
    lines = text.splitlines()
    first = next((i for i, line in enumerate(lines) if line.strip()), None)
    if first is None or lines[first].strip() != f"%%loom {FORMAT_VERSION}":
        raise LoomError(f"{origin}: first non-empty line must be '%%loom {FORMAT_VERSION}'")

    cells: list[Cell] = []
    known_ids: set[str] = set()
    index = first + 1
    while index < len(lines):
        line = lines[index].strip()
        if not line or line.startswith("#"):
            index += 1
            continue
        if not line.startswith(CELL_MARKER + " "):
            raise LoomError(f"{origin}:{index + 1}: expected '%%cell' or a comment")
        attrs = _parse_attributes(line[len(CELL_MARKER):].strip())
        cell_id = attrs.get("id", "")
        language_raw = attrs.get("language", "").lower()
        language = LANGUAGE_ALIASES.get(language_raw, language_raw)
        mode = attrs.get("mode", "run").lower()
        if not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_.-]{0,63}", cell_id):
            raise LoomError(f"{origin}:{index + 1}: invalid or missing cell id")
        if cell_id in known_ids:
            raise LoomError(f"{origin}:{index + 1}: duplicate cell id {cell_id!r}")
        if language not in SUPPORTED_LANGUAGES:
            raise LoomError(f"{origin}:{index + 1}: unsupported language {language_raw!r}")
        if mode not in {"run", "build", "check"}:
            raise LoomError(f"{origin}:{index + 1}: mode must be run, build or check")
        try:
            timeout = int(attrs.get("timeout", "60"))
        except ValueError as exc:
            raise LoomError(f"{origin}:{index + 1}: timeout must be an integer") from exc
        if timeout < 1 or timeout > 600:
            raise LoomError(f"{origin}:{index + 1}: timeout must be between 1 and 600 seconds")
        needs = tuple(item for item in attrs.get("needs", "").split(",") if item)
        if len(set(needs)) != len(needs) or cell_id in needs:
            raise LoomError(f"{origin}:{index + 1}: invalid or repeated dependency in needs")

        index += 1
        body: list[str] = []
        while index < len(lines) and lines[index].strip() != END_MARKER:
            if lines[index].strip().startswith(CELL_MARKER):
                raise LoomError(f"{origin}:{index + 1}: nested cell; missing %%end")
            body.append(lines[index])
            index += 1
        if index >= len(lines):
            raise LoomError(f"{origin}: cell {cell_id!r} is missing %%end")
        if not any(part.strip() for part in body):
            raise LoomError(f"{origin}: cell {cell_id!r} has an empty body")
        cells.append(Cell(cell_id, language, mode, needs, "\n".join(body) + "\n", timeout))
        known_ids.add(cell_id)
        index += 1

    if not cells:
        raise LoomError(f"{origin}: at least one %%cell block is required")
    _validate_graph(cells, origin)
    return cells


def _validate_graph(cells: list[Cell], origin: str) -> None:
    by_id = {cell.cell_id: cell for cell in cells}
    for cell in cells:
        missing = [dep for dep in cell.needs if dep not in by_id]
        if missing:
            raise LoomError(f"{origin}: cell {cell.cell_id!r} has unknown dependencies: {', '.join(missing)}")
    remaining = {cell.cell_id: set(cell.needs) for cell in cells}
    completed: set[str] = set()
    while remaining:
        ready = {cell_id for cell_id, deps in remaining.items() if deps <= completed}
        if not ready:
            cycle_nodes = ", ".join(sorted(remaining))
            raise LoomError(f"{origin}: dependency cycle detected among: {cycle_nodes}")
        completed.update(ready)
        for cell_id in ready:
            del remaining[cell_id]


def _which(*candidates: str) -> str:
    for candidate in candidates:
        found = shutil.which(candidate)
        if found:
            return found
    raise LoomError(f"required toolchain not found (tried: {', '.join(candidates)})")


def _executable_suffix() -> str:
    return ".exe" if os.name == "nt" else ""


async def _run_process(argv: list[str], cwd: Path, env: dict[str, str], timeout: int) -> tuple[int, str, str]:
    try:
        proc = await asyncio.create_subprocess_exec(
            *argv, cwd=str(cwd), env=env,
            stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE,
        )
    except FileNotFoundError as exc:
        raise LoomError(f"toolchain executable not found: {argv[0]}") from exc
    try:
        stdout_b, stderr_b = await asyncio.wait_for(proc.communicate(), timeout=timeout)
    except asyncio.TimeoutError:
        proc.kill()
        await proc.communicate()
        raise LoomError(f"process exceeded {timeout}s timeout: {Path(argv[0]).name}")
    return proc.returncode or 0, stdout_b.decode("utf-8", "replace"), stderr_b.decode("utf-8", "replace")


def _prepare_csharp(cell_dir: Path, source: Path) -> tuple[Path, Path]:
    project = cell_dir / "LoomCell.csproj"
    project.write_text(
        '<Project Sdk="Microsoft.NET.Sdk">\n'
        '  <PropertyGroup>\n'
        '    <OutputType>Exe</OutputType>\n'
        '    <TargetFramework>net8.0</TargetFramework>\n'
        '    <ImplicitUsings>enable</ImplicitUsings>\n'
        '    <Nullable>enable</Nullable>\n'
        '  </PropertyGroup>\n'
        '</Project>\n', encoding="utf-8"
    )
    target = cell_dir / "Program.cs"
    target.write_text(source.read_text(encoding="utf-8"), encoding="utf-8")
    return project, target


async def _execute_cell(cell: Cell, output_root: Path, dependency_outputs: dict[str, str]) -> dict[str, Any]:
    cell_dir = output_root / "cells" / cell.cell_id
    cell_dir.mkdir(parents=True, exist_ok=True)
    ext = {
        "python": ".py", "javascript": ".js", "typescript": ".ts", "c11": ".c",
        "cpp17": ".cpp", "rust": ".rs", "go": ".go", "lua": ".lua",
        "csharp": ".cs", "reaper": ".rpr", "bash": ".sh", "java": ".java",
        "php": ".php", "ruby": ".rb", "perl": ".pl", "swift": ".swift",
        "haskell": ".hs",
    }[cell.language]
    source = cell_dir / ("Main" + ext if cell.language == "java" else "main" + ext)
    source.write_text(cell.source, encoding="utf-8", newline="\n")
    artifact_dir = output_root / "artifacts" / cell.cell_id
    artifact_dir.mkdir(parents=True, exist_ok=True)
    env = os.environ.copy()
    env.update({
        "VHS_LOOM_CELL": cell.cell_id,
        "VHS_LOOM_LANGUAGE": cell.language,
        "VHS_LOOM_OUTPUT_DIR": str(artifact_dir.resolve()),
        "VHS_LOOM_DEPENDENCIES": json.dumps(dependency_outputs, sort_keys=True),
    })
    started = time.monotonic()
    commands: list[list[str]] = []
    run_command: list[str] | None = None
    executable = artifact_dir / ("loom-cell" + _executable_suffix())

    lang = cell.language
    if lang == "python":
        if cell.mode == "check": commands = [[sys.executable, "-m", "py_compile", str(source)]]
        elif cell.mode == "build": shutil.copy2(source, artifact_dir / source.name)
        else: run_command = [sys.executable, "-u", str(source)]
    elif lang == "javascript":
        node = _which("node")
        if cell.mode == "check": commands = [[node, "--check", str(source)]]
        elif cell.mode == "build": shutil.copy2(source, artifact_dir / source.name)
        else: run_command = [node, str(source)]
    elif lang == "typescript":
        tsc = shutil.which("tsc")
        tsx = shutil.which("tsx")
        node = _which("node")
        if cell.mode == "check":
            if tsc: commands = [[tsc, "--noEmit", "--target", "ES2022", str(source)]]
            elif tsx: commands = [[tsx, "--no-cache", str(source)]]
            else: raise LoomError("TypeScript requires 'tsc' or 'tsx'")
        elif cell.mode == "build":
            if not tsc: raise LoomError("TypeScript build requires 'tsc'")
            commands = [[tsc, "--target", "ES2022", "--module", "commonjs", "--outDir", str(artifact_dir), str(source)]]
        elif tsx:
            run_command = [tsx, str(source)]
        elif tsc:
            commands = [[tsc, "--target", "ES2022", "--module", "commonjs", "--outDir", str(artifact_dir), str(source)]]
            run_command = [node, str(artifact_dir / (source.stem + ".js"))]
        else: raise LoomError("TypeScript requires 'tsx' or 'tsc'")
    elif lang in {"c11", "cpp17"}:
        compiler = _which(*(('cc', 'gcc', 'clang') if lang == "c11" else ('c++', 'g++', 'clang++')))
        standard = "c11" if lang == "c11" else "c++17"
        if cell.mode == "check": commands = [[compiler, f"-std={standard}", "-fsyntax-only", str(source)]]
        else:
            commands = [[compiler, f"-std={standard}", "-O2", str(source), "-o", str(executable)]]
            if cell.mode == "run": run_command = [str(executable)]
    elif lang == "rust":
        rustc = _which("rustc")
        if cell.mode == "check": commands = [[rustc, "--edition=2021", "--emit=metadata", str(source), "-o", str(artifact_dir / "cell.rmeta")]]
        else:
            commands = [[rustc, "--edition=2021", "-O", str(source), "-o", str(executable)]]
            if cell.mode == "run": run_command = [str(executable)]
    elif lang == "go":
        go = _which("go")
        if cell.mode == "check": commands = [[go, "test", str(source)]]
        else:
            commands = [[go, "build", "-o", str(executable), str(source)]]
            if cell.mode == "run": run_command = [str(executable)]
    elif lang == "csharp":
        dotnet = _which("dotnet")
        project, _ = _prepare_csharp(cell_dir, source)
        if cell.mode == "check": commands = [[dotnet, "build", str(project), "--configuration", "Release", "--verbosity", "quiet"]]
        elif cell.mode == "build": commands = [[dotnet, "publish", str(project), "--configuration", "Release", "--output", str(artifact_dir), "--verbosity", "quiet"]]
        else: run_command = [dotnet, "run", "--project", str(project), "--configuration", "Release", "--verbosity", "quiet"]
    elif lang == "reaper":
        if cell.mode == "build": shutil.copy2(source, artifact_dir / source.name)
        elif cell.mode == "check": commands = [[sys.executable, "-m", "reaper", "--check", str(source)]]
        else: run_command = [sys.executable, "-m", "reaper", str(source)]
    elif lang == "bash":
        bash = _which("bash")
        if cell.mode == "check": commands = [[bash, "-n", str(source)]]
        elif cell.mode == "build": shutil.copy2(source, artifact_dir / source.name)
        else: run_command = [bash, str(source)]
    elif lang == "java":
        javac = _which("javac")
        java = _which("java")
        if cell.mode == "check": commands = [[javac, "-d", str(artifact_dir), str(source)]]
        elif cell.mode == "build": commands = [[javac, "-d", str(artifact_dir), str(source)]]
        else:
            commands = [[javac, "-d", str(artifact_dir), str(source)]]
            run_command = [java, "-cp", str(artifact_dir), "Main"]
    elif lang in {"lua", "php", "ruby", "perl", "swift", "haskell"}:
        tools = {"lua": ("lua",), "php": ("php",), "ruby": ("ruby",), "perl": ("perl",), "swift": ("swiftc",), "haskell": ("runghc",)}
        tool = _which(*tools[lang])
        if lang == "lua":
            if cell.mode == "check":
                luac = _which("luac")
                commands = [[luac, "-p", str(source)]]
            elif cell.mode == "build": shutil.copy2(source, artifact_dir / source.name)
            else: run_command = [tool, str(source)]
        elif lang == "php":
            if cell.mode == "check": commands = [[tool, "-l", str(source)]]
            elif cell.mode == "build": shutil.copy2(source, artifact_dir / source.name)
            else: run_command = [tool, str(source)]
        elif lang == "ruby":
            if cell.mode == "check": commands = [[tool, "-c", str(source)]]
            elif cell.mode == "build": shutil.copy2(source, artifact_dir / source.name)
            else: run_command = [tool, str(source)]
        elif lang == "perl":
            if cell.mode == "check": commands = [[tool, "-c", str(source)]]
            elif cell.mode == "build": shutil.copy2(source, artifact_dir / source.name)
            else: run_command = [tool, str(source)]
        elif lang == "swift":
            if cell.mode == "check": commands = [[tool, "-typecheck", str(source)]]
            else:
                commands = [[tool, str(source), "-o", str(executable)]]
                if cell.mode == "run": run_command = [str(executable)]
        elif lang == "haskell":
            if cell.mode == "check": commands = [[_which("ghc"), "-fno-code", str(source)]]
            elif cell.mode == "build":
                ghc = _which("ghc")
                commands = [[ghc, "-O2", str(source), "-o", str(executable)]]
            else: run_command = [tool, str(source)]
    else:
        raise LoomError(f"no adapter implemented for {lang}")

    logs: list[str] = []
    for argv in commands:
        code, stdout, stderr = await _run_process(argv, cell_dir, env, cell.timeout)
        if stdout: logs.append(stdout.rstrip())
        if stderr: logs.append(stderr.rstrip())
        if code != 0:
            raise LoomError(f"cell {cell.cell_id} ({lang}) command failed with exit code {code}: {' '.join(argv)}\n{stderr or stdout}")
    if run_command:
        code, stdout, stderr = await _run_process(run_command, cell_dir, env, cell.timeout)
        if stdout: logs.append(stdout.rstrip())
        if stderr: logs.append(stderr.rstrip())
        if code != 0:
            raise LoomError(f"cell {cell.cell_id} ({lang}) exited with code {code}:\n{stderr or stdout}")
    return {
        "id": cell.cell_id, "language": lang, "mode": cell.mode,
        "status": "passed", "duration_ms": round((time.monotonic() - started) * 1000),
        "output": "\n".join(logs), "artifact_dir": str(artifact_dir.resolve()),
    }


async def run_cells(cells: list[Cell], output_root: Path, jobs: int) -> list[dict[str, Any]]:
    output_root.mkdir(parents=True, exist_ok=True)
    by_id = {cell.cell_id: cell for cell in cells}
    pending = set(by_id)
    results: dict[str, dict[str, Any]] = {}
    semaphore = asyncio.Semaphore(max(1, jobs))

    async def guarded(cell: Cell) -> dict[str, Any]:
        async with semaphore:
            dependency_outputs = {dep: results[dep]["artifact_dir"] for dep in cell.needs}
            return await _execute_cell(cell, output_root, dependency_outputs)

    while pending:
        ready = sorted(cell_id for cell_id in pending if set(by_id[cell_id].needs) <= set(results))
        if not ready:
            raise LoomError("scheduler reached a blocked state (dependency cycle or failed dependency)")
        batch = await asyncio.gather(*(guarded(by_id[cell_id]) for cell_id in ready), return_exceptions=True)
        errors: list[str] = []
        for cell_id, result in zip(ready, batch):
            if isinstance(result, BaseException):
                errors.append(f"{cell_id}: {result}")
            else:
                results[cell_id] = result
                pending.remove(cell_id)
        if errors:
            raise LoomError("\n".join(errors))

    ordered = [results[cell.cell_id] for cell in cells]
    (output_root / "loom-build.json").write_text(
        json.dumps({"format": FORMAT_VERSION, "cells": ordered}, indent=2) + "\n",
        encoding="utf-8",
    )
    return ordered


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run mixed-language %%cell blocks concurrently.")
    parser.add_argument("source", nargs="?", help=".loom source file")
    parser.add_argument("--check", action="store_true", help="validate format and dependency graph only")
    parser.add_argument("--list-languages", action="store_true", help="list registered language adapters")
    parser.add_argument("--jobs", type=int, default=min(8, os.cpu_count() or 1), help="maximum concurrent cells")
    parser.add_argument("--out", default="build/loom", help="artifact and result directory")
    args = parser.parse_args(argv)
    if args.list_languages:
        print("\n".join(sorted(SUPPORTED_LANGUAGES)))
        return 0
    if not args.source:
        parser.error("source is required unless --list-languages is used")
    if args.jobs < 1 or args.jobs > 128:
        parser.error("--jobs must be between 1 and 128")
    path = Path(args.source)
    try:
        cells = parse_source(path.read_text(encoding="utf-8"), str(path))
        if args.check:
            print(f"LOOM_FORMAT_OK: {len(cells)} cells; dependency graph is acyclic")
            return 0
        results = asyncio.run(run_cells(cells, Path(args.out), args.jobs))
        for result in results:
            print(f"[{result['status']}] {result['id']} ({result['language']}, {result['duration_ms']} ms)")
            if result["output"]:
                print(result["output"])
        print(f"LOOM_RUN_OK: {len(results)} cells; max parallelism={args.jobs}")
        return 0
    except (OSError, LoomError) as exc:
        print(f"LOOM_ERROR: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
