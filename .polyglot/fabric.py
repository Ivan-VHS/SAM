#!/usr/bin/env python3
"""Polyglot Fabric bootstrap: validate, inspect and package mixed-language sources."""
from __future__ import annotations
import argparse
import concurrent.futures
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
CONFIG_PATH = ROOT / ".polyglot" / "fabric.v1.json"
HEADER = re.compile(
    r"^%%\[language=(?P<language>[A-Za-z0-9_+#.-]+)"
    r"(?:\s+id=(?P<id>[A-Za-z0-9_.-]+))?"
    r"(?:\s+depends=(?P<depends>[A-Za-z0-9_,.-]+))?"
    r"(?:\s+mode=(?P<mode>native|wasm))?\]$"
)
EXTENSIONS = {
    "c": ".c", "c11": ".c", "c17": ".c", "c++": ".cpp", "c++20": ".cpp",
    "cpp": ".cpp", "rust": ".rs", "go": ".go", "python": ".py",
    "javascript": ".mjs", "typescript": ".ts", "swift": ".swift", "lua": ".lua",
    "shell": ".sh", "bash": ".sh", "assembly": ".s", "reaper": ".rpr",
    "erlang": ".erl", "haskell": ".hs", "php": ".php", "kotlin": ".kt",
    "c#": ".cs", "sql": ".sql", "zig": ".zig", "html": ".html",
    "web ui": ".html", "css": ".css", "qt style sheets": ".qss",
}

class FabricError(Exception):
    pass

def read_json(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise FabricError(f"cannot read {path}: {exc}") from exc
    if not isinstance(value, dict):
        raise FabricError(f"{path} must contain a JSON object")
    return value

def load_config() -> dict[str, Any]:
    config = read_json(CONFIG_PATH)
    if config.get("schema_version") != 1:
        raise FabricError("fabric.v1.json schema_version must be 1")
    if config.get("execution", {}).get("strategy") != "parallel-dag":
        raise FabricError("execution.strategy must be parallel-dag")
    for backend in ("native", "wasm"):
        if config.get("backends", {}).get(backend, {}).get("enabled") is not True:
            raise FabricError(f"{backend} backend must be enabled")
    return config

def discover_languages(config: dict[str, Any]) -> list[dict[str, Any]]:
    manifest_path = ROOT / config.get("language_manifest", ".github/language-engineering.v1.json")
    languages: list[dict[str, Any]] = []
    if manifest_path.is_file():
        manifest = read_json(manifest_path)
        raw = manifest.get("languages", [])
        if not isinstance(raw, list):
            raise FabricError("language manifest 'languages' must be an array")
        for entry in raw:
            if isinstance(entry, dict) and str(entry.get("name", "")).strip():
                languages.append({"name": str(entry["name"]).strip(), "extensions": entry.get("extensions", [])})
    else:
        seen: dict[str, set[str]] = {}
        ignored = {".git", ".venv", "venv", "node_modules", "build", "dist", "target"}
        names = {
            "rpr": "Reaper", "py": "Python", "c": "C", "h": "C", "cpp": "C++",
            "hpp": "C++", "rs": "Rust", "go": "Go", "js": "JavaScript",
            "mjs": "JavaScript", "ts": "TypeScript", "swift": "Swift", "lua": "Lua",
            "sh": "Shell", "s": "Assembly", "asm": "Assembly", "html": "HTML",
            "css": "CSS", "qss": "Qt Style Sheets", "cs": "C#", "kt": "Kotlin",
            "kts": "Kotlin", "sql": "SQL", "erl": "Erlang", "hs": "Haskell",
            "php": "PHP", "zig": "Zig",
        }
        for path in ROOT.rglob("*"):
            if not path.is_file() or any(part in ignored for part in path.parts):
                continue
            ext = path.suffix.lower().lstrip(".")
            if ext in names:
                seen.setdefault(names[ext], set()).add(ext)
        languages = [{"name": name, "extensions": sorted(exts)} for name, exts in sorted(seen.items())]
    if not languages:
        raise FabricError("no source languages found in the repository")
    return languages

def language_is_declared(language: str, declared: set[str]) -> bool:
    def tokens(value: str) -> set[str]:
        parts = re.split(r"\s+and\s+|[/&,]", value, flags=re.IGNORECASE)
        return {re.sub(r"[^a-z0-9]", "", part.casefold()) for part in parts if part.strip()}
    wanted = tokens(language)
    return any(wanted & tokens(entry) for entry in declared)

def parse_poly(path: Path, declared: set[str]) -> list[dict[str, Any]]:
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except (OSError, UnicodeDecodeError) as exc:
        raise FabricError(f"cannot read poly source {path}: {exc}") from exc
    components: list[dict[str, Any]] = []
    current: dict[str, Any] | None = None
    body: list[str] = []
    for line_number, line in enumerate(lines, start=1):
        if line.startswith("%%[language="):
            if current is not None:
                current["source"] = "\n".join(body) + "\n"
                components.append(current)
            match = HEADER.fullmatch(line.strip())
            if not match:
                raise FabricError(f"invalid section header at {path}:{line_number}")
            language = match.group("language")
            if not language_is_declared(language, declared):
                raise FabricError(f"language '{language}' at line {line_number} is not in the repository language manifest")
            current = {
                "language": language,
                "id": match.group("id") or f"component-{len(components) + 1}",
                "depends": [x for x in (match.group("depends") or "").split(",") if x],
                "mode": match.group("mode") or "native",
                "line": line_number,
            }
            body = []
        elif line.strip() == "%%[end]":
            if current is None:
                raise FabricError(f"orphan %%[end] at {path}:{line_number}")
            current["source"] = "\n".join(body) + "\n"
            components.append(current)
            current = None
            body = []
        elif current is not None:
            body.append(line)
        elif line.strip() and not line.lstrip().startswith("#"):
            raise FabricError(f"content outside a language section at {path}:{line_number}")
    if current is not None:
        current["source"] = "\n".join(body) + "\n"
        components.append(current)
    if not components:
        raise FabricError(f"{path} contains no %%[language=...] sections")
    validate_graph(components)
    return components

def validate_graph(components: list[dict[str, Any]]) -> None:
    ids = [item["id"] for item in components]
    if len(ids) != len(set(ids)):
        raise FabricError("component ids must be unique")
    known = set(ids)
    for item in components:
        missing = sorted(set(item["depends"]) - known)
        if missing:
            raise FabricError(f"component {item['id']} depends on unknown component(s): {', '.join(missing)}")
    state: dict[str, int] = {}
    by_id = {item["id"]: item for item in components}
    def visit(node: str) -> None:
        if state.get(node) == 1:
            raise FabricError(f"dependency cycle detected at component {node}")
        if state.get(node) == 2:
            return
        state[node] = 1
        for dependency in by_id[node]["depends"]:
            visit(dependency)
        state[node] = 2
    for node in ids:
        visit(node)

def adapter_for(config: dict[str, Any], language: str, mode: str) -> list[str] | None:
    adapters = config.get("adapters", {})
    key = language.casefold()
    entry = adapters.get(key)
    if entry is None:
        for candidate, value in adapters.items():
            aliases = [str(x).casefold() for x in value.get("aliases", [])]
            if key == candidate.casefold() or key in aliases:
                entry = value
                break
    if not isinstance(entry, dict):
        return None
    command = entry.get(mode)
    return command if isinstance(command, list) and command else None

def command_tool_exists(command: list[str]) -> bool:
    return bool(command) and shutil.which(command[0]) is not None

def inspect(args: argparse.Namespace) -> int:
    config = load_config()
    languages = discover_languages(config)
    declared = {str(item["name"]).casefold() for item in languages}
    components = parse_poly(Path(args.source), declared)
    print(json.dumps({"source": str(args.source), "components": [
        {k: v for k, v in item.items() if k != "source"} for item in components
    ]}, indent=2))
    return 0

def doctor(_: argparse.Namespace) -> int:
    config = load_config()
    languages = discover_languages(config)
    print(f"POLYGLOT_FABRIC:OK languages={len(languages)}")
    for item in languages:
        name = item["name"]
        native = adapter_for(config, name, "native")
        wasm = adapter_for(config, name, "wasm")
        native_status = "configured+available" if native and command_tool_exists(native) else ("toolchain-missing" if native else "adapter-unconfigured")
        wasm_status = "configured+available" if wasm and command_tool_exists(wasm) else ("toolchain-missing" if wasm else "adapter-unconfigured")
        print(f"  {name}: native={native_status}; wasm={wasm_status}")
    return 0

def build(args: argparse.Namespace) -> int:
    config = load_config()
    languages = discover_languages(config)
    declared = {str(item["name"]).casefold() for item in languages}
    source_path = Path(args.source).resolve()
    components = parse_poly(source_path, declared)
    output_root = Path(args.out).resolve()
    output_root.mkdir(parents=True, exist_ok=True)
    by_id = {item["id"]: item for item in components}
    statuses: dict[str, dict[str, Any]] = {}
    pending = set(by_id)
    max_workers = max(1, int(args.jobs or config.get("execution", {}).get("max_workers") or (os.cpu_count() or 2)))
    def compile_one(item: dict[str, Any]) -> dict[str, Any]:
        mode = args.mode if args.mode != "auto" else item["mode"]
        suffix = EXTENSIONS.get(item["language"].casefold(), ".txt")
        component_dir = output_root / item["id"]
        component_dir.mkdir(parents=True, exist_ok=True)
        source_file = component_dir / ("source" + suffix)
        source_file.write_text(item["source"], encoding="utf-8")
        command = adapter_for(config, item["language"], mode)
        if not command:
            return {"id": item["id"], "language": item["language"], "mode": mode,
                    "status": "source-packaged-adapter-unconfigured", "source": str(source_file)}
        if not command_tool_exists(command):
            return {"id": item["id"], "language": item["language"], "mode": mode,
                    "status": "source-packaged-toolchain-missing", "source": str(source_file), "tool": command[0]}
        output_file = component_dir / ("module.wasm" if mode == "wasm" else "module.o")
        argv = [part.format(source=str(source_file), output=str(output_file), root=str(ROOT), module=item["id"])
                for part in command]
        result = subprocess.run(argv, cwd=ROOT, text=True, capture_output=True, check=False)
        if result.returncode:
            raise FabricError(f"{item['id']} compile failed ({result.returncode}): {result.stderr.strip() or result.stdout.strip()}")
        return {"id": item["id"], "language": item["language"], "mode": mode,
                "status": "compiled", "source": str(source_file), "artifact": str(output_file), "argv": argv}
    while pending:
        ready = [by_id[node] for node in sorted(pending)
                 if all(dependency in statuses for dependency in by_id[node]["depends"])]
        if not ready:
            raise FabricError("scheduler stalled: dependency graph is not executable")
        with concurrent.futures.ThreadPoolExecutor(max_workers=max_workers) as pool:
            futures = {pool.submit(compile_one, item): item["id"] for item in ready}
            for future in concurrent.futures.as_completed(futures):
                component_id = futures[future]
                statuses[component_id] = future.result()
                pending.remove(component_id)
    artifact = {
        "schema_version": 1,
        "format": "polyglot-component-bundle",
        "source": str(source_path),
        "backends": ["native", "wasm"],
        "execution": "parallel-dag",
        "components": [statuses[item["id"]] for item in components],
        "linking": "adapter-driven; source-only components are not claimed as linked binaries",
    }
    (output_root / "artifact-manifest.v1.json").write_text(json.dumps(artifact, indent=2) + "\n", encoding="utf-8")
    print(f"POLYGLOT_FABRIC:PACKAGED components={len(components)} compiled={sum(x['status'] == 'compiled' for x in statuses.values())} output={output_root}")
    if args.strict and any(x["status"] != "compiled" for x in statuses.values()):
        raise FabricError("strict build requested but one or more components lack a configured/available adapter")
    return 0

def self_test(_: argparse.Namespace) -> int:
    declared = {"python", "c11/c17", "reaper", "qt style sheets"}
    import tempfile
    with tempfile.TemporaryDirectory() as temporary:
        source = Path(temporary) / "demo.poly"
        source.write_text(
            "%%[language=Python id=prep]\nprint('prepare')\n%%[end]\n"
            "%%[language=C17 id=native depends=prep mode=native]\nint main(void) { return 0; }\n%%[end]\n"
            "%%[language=Reaper id=policy depends=native]\napp = 'demo'\n%%[end]\n"
            "%%[language=Qt-Style-Sheets id=theme]\nQWidget {}\n%%[end]\n",
            encoding="utf-8",
        )
        parsed = parse_poly(source, declared)
        assert [x["id"] for x in parsed] == ["prep", "native", "policy", "theme"]
        validate_graph(parsed)
        source.write_text("%%[language=Python id=a depends=b]\nx=1\n%%[end]\n%%[language=C17 id=b depends=a]\ny=2\n%%[end]\n", encoding="utf-8")
        try:
            parse_poly(source, declared)
        except FabricError as exc:
            assert "cycle" in str(exc)
        else:
            raise AssertionError("dependency cycle was not rejected")
    print("POLYGLOT_FABRIC_SELF_TEST:PASS parser=1 graph=1 cycle_guard=1")
    return 0

def main() -> int:
    parser = argparse.ArgumentParser(prog="polyglot-fabric", description=__doc__)
    subparsers = parser.add_subparsers(dest="command", required=True)
    subparsers.add_parser("doctor", help="inspect detected language adapters").set_defaults(func=doctor)
    subparsers.add_parser("self-test", help="run offline contract tests").set_defaults(func=self_test)
    inspect_parser = subparsers.add_parser("inspect", help="parse and validate a .poly source")
    inspect_parser.add_argument("source")
    inspect_parser.set_defaults(func=inspect)
    build_parser = subparsers.add_parser("build", help="compile configured adapters and package all components")
    build_parser.add_argument("source")
    build_parser.add_argument("--mode", choices=("auto", "native", "wasm"), default="auto")
    build_parser.add_argument("--out", default="build/polyglot-fabric")
    build_parser.add_argument("--jobs", type=int, default=0)
    build_parser.add_argument("--strict", action="store_true")
    build_parser.set_defaults(func=build)
    args = parser.parse_args()
    try:
        return args.func(args)
    except FabricError as exc:
        print(f"POLYGLOT_FABRIC:ERROR: {exc}", file=sys.stderr)
        return 2

if __name__ == "__main__":
    raise SystemExit(main())
