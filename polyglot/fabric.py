#!/usr/bin/env python3
"""VHS Polyglot Fabric: .poly extraction plus concurrent multi-language build/run."""
from __future__ import annotations
import argparse, asyncio, json, os, re, shlex, sys, tempfile
from pathlib import Path

SCHEMA = "vhs.polyglot-fabric.v1"
ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.-]{0,63}$")
LANG = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_+.-]{0,63}$")
TOKEN = re.compile(r"\{(root|build|source|output|module|language|dep:[A-Za-z0-9][A-Za-z0-9_.-]{0,63})\}")

class FabricError(Exception):
    pass

def safe_path(value: str, label: str) -> Path:
    path = Path(value)
    if not value or path.is_absolute() or ".." in path.parts:
        raise FabricError(f"{label} must be a non-empty relative path: {value!r}")
    return path

def parse_poly(path: Path):
    cells, active, body = {}, None, []
    for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(keepends=True), 1):
        marker = line.strip()
        if active is None:
            if not marker or marker.startswith("#") or marker == "%%polyglot 1":
                continue
            if not marker.startswith("%%module "):
                raise FabricError(f"{path}:{number}: text outside a module block")
            fields = {}
            try: parts = shlex.split(marker[9:])
            except ValueError as exc: raise FabricError(f"{path}:{number}: {exc}") from exc
            for part in parts:
                if "=" not in part: raise FabricError(f"{path}:{number}: expected key=value")
                key, value = part.split("=", 1)
                if key in fields or not value: raise FabricError(f"{path}:{number}: duplicate or empty {key}")
                fields[key] = value
            if set(fields) != {"id", "language", "path"}:
                raise FabricError(f"{path}:{number}: use id= language= path=")
            mid, lang, rel = fields["id"], fields["language"], fields["path"]
            safe_path(rel, "cell path")
            if not ID.fullmatch(mid) or not LANG.fullmatch(lang) or mid in cells:
                raise FabricError(f"{path}:{number}: invalid or duplicate module/language id")
            active, body = (mid, lang, rel, number), []
        elif marker == "%%endmodule":
            mid, lang, rel, _ = active
            cells[mid] = (lang, rel, "".join(body))
            active, body = None, []
        else: body.append(line)
    if active: raise FabricError(f"{path}:{active[3]}: missing %%endmodule")
    if not cells: raise FabricError(f"{path}: no module blocks")
    return cells

class Fabric:
    def __init__(self, root: Path, manifest: Path):
        self.root = root.resolve()
        self.manifest_path = manifest if manifest.is_absolute() else self.root / manifest
        self.build = self.root / "build/polyglot"
        self.modules, self.sources, self.cells = {}, {}, {}

    def load(self):
        try: data = json.loads(self.manifest_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc: raise FabricError(f"cannot load manifest: {exc}") from exc
        if not isinstance(data, dict) or data.get("schema") != SCHEMA:
            raise FabricError(f"manifest schema must be {SCHEMA}")
        self.limit = data.get("max_parallel", 0) or (os.cpu_count() or 2)
        if not isinstance(self.limit, int) or self.limit < 1: raise FabricError("max_parallel must be zero or a positive integer")
        items = data.get("modules")
        if not isinstance(items, list) or not items: raise FabricError("manifest must register at least one module")
        for m in items:
            mid, lang = m.get("id"), m.get("language")
            if not isinstance(mid, str) or not ID.fullmatch(mid) or mid in self.modules:
                raise FabricError(f"invalid or duplicate module id: {mid!r}")
            if not isinstance(lang, str) or not LANG.fullmatch(lang): raise FabricError(f"{mid}: invalid language id")
            for key in ("build", "run"):
                cmds = m.get(key, [])
                if not isinstance(cmds, list) or any(not isinstance(c, list) or not c or not all(isinstance(x, str) for x in c) for c in cmds):
                    raise FabricError(f"{mid}: {key} must be arrays of argv arrays")
            if not m.get("build") and not m.get("run"): raise FabricError(f"{mid}: declare build or run commands")
            for key in ("build_depends_on", "run_depends_on"):
                if not isinstance(m.get(key, []), list): raise FabricError(f"{mid}: {key} must be an array")
            if not isinstance(m.get("env", {}), dict): raise FabricError(f"{mid}: env must be an object")
            self.modules[mid] = m

    def output(self, mid):
        p = safe_path(self.modules[mid].get("output", f"build/polyglot/artifacts/{mid}"), f"{mid} output")
        out = (self.root / p).resolve()
        if not out.is_relative_to(self.root): raise FabricError(f"{mid}: output escapes repository")
        return out

    def source_list(self, mid):
        if mid in self.sources: return self.sources[mid]
        m, paths = self.modules[mid], []
        refs = [m["source"]] if m.get("source") else m.get("sources", [])
        for ref in refs:
            rel, sep, cell_id = ref.rpartition("#")
            p = safe_path(rel if sep else ref, f"{mid} source")
            source = (self.root / p).resolve()
            if not source.is_relative_to(self.root) or not source.is_file():
                raise FabricError(f"{mid}: source not found inside repository: {ref}")
            if sep:
                if source.suffix != ".poly": raise FabricError(f"{mid}: #cell references require .poly")
                key = str(source)
                if key not in self.cells: self.cells[key] = parse_poly(source)
                if cell_id not in self.cells[key]: raise FabricError(f"{mid}: cell {cell_id!r} not found in {rel}")
                lang, cell_path, content = self.cells[key][cell_id]
                if lang != m["language"]: raise FabricError(f"{mid}: cell language {lang} does not match manifest {m['language']}")
                generated = self.build / "generated" / p.parent / p.stem / cell_id / safe_path(cell_path, "cell path")
                generated.parent.mkdir(parents=True, exist_ok=True)
                generated.write_text(content, encoding="utf-8")
                source = generated
            paths.append(source)
        self.sources[mid] = paths
        return paths

    def validate(self):
        for mid, m in self.modules.items():
            paths = self.source_list(mid)
            for key in ("build_depends_on", "run_depends_on"):
                for dep in m.get(key, []):
                    if dep not in self.modules: raise FabricError(f"{mid}: unknown dependency {dep!r}")
            for cmds in (m.get("build", []), m.get("run", [])):
                for cmd in cmds:
                    for arg in cmd:
                        if "{source}" in arg and not paths: raise FabricError(f"{mid}: {{source}} used without source")
                        if "{sources}" in arg and arg != "{sources}": raise FabricError("{sources} must be a standalone argument")
                        for dep in re.findall(r"\{dep:([^}]+)\}", arg):
                            if dep not in self.modules: raise FabricError(f"{mid}: unknown output dependency {dep!r}")
            self.output(mid)
        self._cycles("build_depends_on"); self._cycles("run_depends_on")

    def _cycles(self, key):
        done, active = set(), set()
        def visit(mid):
            if mid in active: raise FabricError(f"dependency cycle in {key}: {mid}")
            if mid in done: return
            active.add(mid)
            for dep in self.modules[mid].get(key, []): visit(dep)
            active.remove(mid); done.add(mid)
        for mid in self.modules: visit(mid)

    def env(self, mid):
        m, env = self.modules[mid], os.environ.copy()
        env.update({"POLYGLOT_MODULE": mid, "POLYGLOT_LANGUAGE": m["language"], "POLYGLOT_ROOT": str(self.root),
                    "POLYGLOT_BUILD_DIR": str(self.build), "POLYGLOT_OUTPUT": str(self.output(mid))})
        for dep in set(m.get("build_depends_on", []) + m.get("run_depends_on", [])):
            env["POLYGLOT_DEP_" + re.sub(r"\W", "_", dep).upper() + "_OUTPUT"] = str(self.output(dep))
        for k, v in m.get("env", {}).items(): env[k] = self.expand(v, mid)[0]
        return env

    def expand(self, token, mid):
        m, paths = self.modules[mid], self.source_list(mid)
        values = {"root": str(self.root), "build": str(self.build), "source": str(paths[0]) if paths else "",
                  "output": str(self.output(mid)), "module": mid, "language": m["language"]}
        if token == "{sources}": return [str(p) for p in paths]
        def sub(match):
            key = match.group(1)
            return str(self.output(key[4:])) if key.startswith("dep:") else values[key]
        return [TOKEN.sub(sub, token)]

    def argv(self, command, mid):
        result = []
        for token in command: result.extend(self.expand(token, mid))
        return result

    async def command(self, argv, mid, phase, semaphore):
        async with semaphore:
            print(f"[{mid}:{phase}] $ {shlex.join(argv)}", flush=True)
            try:
                proc = await asyncio.create_subprocess_exec(*argv, cwd=self.root, env=self.env(mid),
                    stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.STDOUT)
            except FileNotFoundError as exc: raise FabricError(f"{mid}: executable not found: {argv[0]}") from exc
            assert proc.stdout
            async for line in proc.stdout: print(f"[{mid}:{phase}] {line.decode(errors='replace').rstrip()}", flush=True)
            code = await proc.wait()
            if code: raise FabricError(f"{mid}: {phase} command exited {code}")

    async def build_all(self):
        self.validate(); self.build.mkdir(parents=True, exist_ok=True)
        semaphore, tasks = asyncio.Semaphore(self.limit), {}
        async def build_one(mid):
            m = self.modules[mid]
            await asyncio.gather(*(tasks[d] for d in m.get("build_depends_on", [])))
            self.output(mid).parent.mkdir(parents=True, exist_ok=True)
            for cmd in m.get("build", []): await self.command(self.argv(cmd, mid), mid, "build", semaphore)
        for mid in self.modules: tasks[mid] = asyncio.create_task(build_one(mid))
        results = await asyncio.gather(*tasks.values(), return_exceptions=True)
        errors = [x for x in results if isinstance(x, BaseException)]
        for error in errors: print(f"[fabric:build] {error}", file=sys.stderr)
        return 1 if errors else 0

    async def run_all(self):
        self.validate()
        active, pumps, failed = {}, {}, asyncio.Event()
        async def stop_all():
            procs = list(active.values())
            for proc in procs:
                if proc.returncode is None: proc.terminate()
            if procs:
                try: await asyncio.wait_for(asyncio.gather(*(p.wait() for p in procs)), 3)
                except asyncio.TimeoutError:
                    for proc in procs:
                        if proc.returncode is None: proc.kill()
                    await asyncio.gather(*(p.wait() for p in procs), return_exceptions=True)
        async def run_one(mid, m):
            for cmd in m.get("run", []):
                if failed.is_set(): return
                argv = self.argv(cmd, mid); print(f"[{mid}:run] $ {shlex.join(argv)}", flush=True)
                try:
                    proc = await asyncio.create_subprocess_exec(*argv, cwd=self.root, env=self.env(mid),
                        stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.STDOUT)
                except FileNotFoundError as exc:
                    failed.set(); await stop_all(); raise FabricError(f"{mid}: executable not found: {argv[0]}") from exc
                active[mid] = proc
                if failed.is_set() and proc.returncode is None: proc.terminate()
                async def pump():
                    assert proc.stdout
                    async for line in proc.stdout: print(f"[{mid}:run] {line.decode(errors='replace').rstrip()}", flush=True)
                    return await proc.wait()
                pumps[mid] = asyncio.create_task(pump())
                code = await pumps[mid]; active.pop(mid, None); pumps.pop(mid, None)
                if code:
                    failed.set(); await stop_all(); raise FabricError(f"{mid}: runtime exited {code}")
        runnable = [(mid, m) for mid, m in self.modules.items() if m.get("run")]
        if not runnable: raise FabricError("no modules declare run commands")
        results = await asyncio.gather(*(run_one(mid, m) for mid, m in runnable), return_exceptions=True)
        errors = [x for x in results if isinstance(x, BaseException)]
        if errors:
            failed.set(); await stop_all(); await asyncio.gather(*pumps.values(), return_exceptions=True)
            for error in errors: print(f"[fabric:run] {error}", file=sys.stderr)
            return 1
        return 0

def self_test():
    with tempfile.TemporaryDirectory(prefix="polyglot-fabric-") as tmp:
        root = Path(tmp); (root / "polyglot").mkdir()
        (root / "polyglot/mixed.poly").write_text(
            "%%polyglot 1\n%%module id=one language=c11 path=src/one.c\nint answer(void){return 42;}\n%%endmodule\n"
            "%%module id=two language=python path=src/two.py\nprint('cell-ok')\n%%endmodule\n", encoding="utf-8")
        manifest = {"schema": SCHEMA, "max_parallel": 2, "modules": [
            {"id": "one", "language": "c11", "source": "polyglot/mixed.poly#one", "build": [[sys.executable, "-c", "import pathlib,sys;pathlib.Path(sys.argv[1]).write_text('ok')", "{output}"]]},
            {"id": "two", "language": "python", "source": "polyglot/mixed.poly#two", "build": [[sys.executable, "-m", "py_compile", "{source}"]], "run": [[sys.executable, "{source}"]]}]}
        (root / "polyglot/fabric.json").write_text(json.dumps(manifest), encoding="utf-8")
        f = Fabric(root, Path("polyglot/fabric.json")); f.load(); f.validate()
        if asyncio.run(f.build_all()) or asyncio.run(f.run_all()): raise FabricError("self-test failed")
    print("VHS_POLYGLOT_FABRIC_SELF_TEST:PASS"); return 0

def main():
    parser = argparse.ArgumentParser(description="Concurrent mixed-language build and runtime coordinator")
    parser.add_argument("command", choices=("validate", "list", "build", "run", "self-test"))
    parser.add_argument("--root", default="."); parser.add_argument("--manifest", default="polyglot/fabric.json")
    args = parser.parse_args()
    if args.command == "self-test":
        try: return self_test()
        except FabricError as exc: print(f"polyglot-fabric: {exc}", file=sys.stderr); return 2
    try:
        fabric = Fabric(Path(args.root), Path(args.manifest)); fabric.load(); fabric.validate()
        if args.command == "validate": print(f"Polyglot Fabric: {len(fabric.modules)} modules validated"); return 0
        if args.command == "list":
            for mid, mod in fabric.modules.items(): print(f"{mid:24} {mod['language']:16} {mod.get('source', ','.join(mod.get('sources', [])))}")
            return 0
        if args.command == "build": return asyncio.run(fabric.build_all())
        if args.command == "run": return asyncio.run(fabric.run_all())
    except FabricError as exc: print(f"polyglot-fabric: {exc}", file=sys.stderr); return 2
    return 0

if __name__ == "__main__": raise SystemExit(main())
