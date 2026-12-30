#!/usr/bin/env python3
"""Polyglot Fabric: multi-language discovery, parallel build and runtime supervision.

Mixed file format:
    %% python name=prepare
    print("ready")
    %% end
    %% javascript name=frontend
    console.log("ready")
    %% end

Each language block is isolated in a temporary source file and executed concurrently.
No project command runs during scan/check. Build targets, services and custom language
runtimes are explicit entries in polyglot.fabric.json.
"""
import argparse
import concurrent.futures
import json
import os
import re
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MANIFEST = ROOT / "polyglot.fabric.json"
SKIP = {".git", ".hg", ".svn", ".venv", "venv", "node_modules", "build", "dist", "target", "__pycache__", ".pytest_cache", ".mypy_cache", ".tox", ".idea", ".vs"}
EXT = {
    ".py":"python", ".pyw":"python", ".js":"javascript", ".mjs":"javascript", ".cjs":"javascript", ".jsx":"javascript", ".ts":"typescript", ".tsx":"typescript",
    ".c":"c", ".h":"c", ".cc":"cpp", ".cpp":"cpp", ".cxx":"cpp", ".hpp":"cpp", ".rs":"rust", ".go":"go", ".java":"java",
    ".cs":"csharp", ".fs":"fsharp", ".fsx":"fsharp", ".vb":"visualbasic", ".rb":"ruby", ".php":"php", ".pl":"perl", ".lua":"lua",
    ".sh":"bash", ".bash":"bash", ".ps1":"powershell", ".rpr":"reaper", ".opl":"opl", ".oplag":"oplag", ".asm":"assembly", ".s":"assembly",
    ".swift":"swift", ".kt":"kotlin", ".kts":"kotlin", ".dart":"dart", ".ex":"elixir", ".exs":"elixir", ".erl":"erlang",
    ".hs":"haskell", ".ml":"ocaml", ".scala":"scala", ".clj":"clojure", ".jl":"julia", ".r":"r", ".zig":"zig", ".nim":"nim", ".sql":"sql"
}
POLY_EXT = {"python":".py", "javascript":".js", "typescript":".ts", "bash":".sh", "powershell":".ps1", "ruby":".rb", "php":".php", "perl":".pl", "lua":".lua", "c":".c", "cpp":".cpp", "rust":".rs", "go":".go", "reaper":".rpr", "opl":".opl", "oplag":".oplag"}
RUNTIMES = {
    "python":{"command":["python","{file}"]}, "javascript":{"command":["node","{file}"]},
    "bash":{"command":["bash","{file}"]}, "powershell":{"command":["pwsh","-File","{file}"]},
    "ruby":{"command":["ruby","{file}"]}, "php":{"command":["php","{file}"]}, "perl":{"command":["perl","{file}"]},
    "lua":{"command":["lua","{file}"]}, "go":{"command":["go","run","{file}"]},
    "c":{"compile":["cc","{file}","-o","{binary}"],"run":["{binary}"]},
    "cpp":{"compile":["c++","-std=c++20","{file}","-o","{binary}"],"run":["{binary}"]},
    "rust":{"compile":["rustc","{file}","-o","{binary}"],"run":["{binary}"]}
}
HEADER = re.compile(r"^%%\s+([A-Za-z0-9_+.#-]+)(?:\s+name=([A-Za-z0-9_.-]+))?\s*$")

def load(path):
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError("cannot read manifest: " + str(exc))
    if not isinstance(data, dict) or data.get("schema_version") != 1:
        raise ValueError("manifest must be an object with schema_version: 1")
    if not isinstance(data.get("build", {}).get("targets", {}), dict):
        raise ValueError("build.targets must be an object")
    if not isinstance(data.get("services", []), list) or not isinstance(data.get("runtimes", {}), dict):
        raise ValueError("services and runtimes must be arrays/objects")
    return data

def sources(root, manifest):
    skip = SKIP | set(manifest.get("discovery", {}).get("exclude_dirs", []))
    overrides = manifest.get("discovery", {}).get("extensions", {})
    for base, dirs, files in os.walk(root):
        dirs[:] = [d for d in dirs if d not in skip and not d.startswith(".")]
        for name in files:
            p = Path(base) / name
            if p.suffix.lower() in EXT or p.suffix in overrides:
                yield p, overrides.get(p.suffix, overrides.get(p.suffix.lower(), EXT.get(p.suffix.lower(), "unknown")))

def scan(root, manifest):
    counts, samples = {}, {}
    for path, lang in sources(root, manifest):
        counts[lang] = counts.get(lang, 0) + 1
        samples.setdefault(lang, [])
        if len(samples[lang]) < 3:
            samples[lang].append(path.relative_to(root).as_posix())
    return {"project":manifest.get("project",{}).get("name",root.name), "files":sum(counts.values()),
            "languages":[{"name":k,"files":counts[k],"examples":samples[k]} for k in sorted(counts)]}

def check(root, manifest):
    errors = []
    for target, value in manifest.get("build", {}).get("targets", {}).items():
        steps = value.get("steps", []) if isinstance(value, dict) else value
        ids = {str(s.get("id", "step-" + str(i+1))) for i,s in enumerate(steps) if isinstance(s,dict)}
        if not isinstance(steps,list):
            errors.append("target " + target + " must have a steps array")
            continue
        for i, step in enumerate(steps):
            if not isinstance(step,dict) or not isinstance(step.get("command"),list) or not step["command"]:
                errors.append("target " + target + " step " + str(i+1) + " needs a command array")
            elif set(step.get("depends_on",[])) - ids:
                errors.append("target " + target + " step " + str(i+1) + " has an unknown dependency")
    for service in manifest.get("services",[]):
        if not isinstance(service,dict) or not isinstance(service.get("command"),list) or not service["command"]:
            errors.append("each service needs a command array")
    if errors:
        for e in errors: print("ERROR:",e,file=sys.stderr)
        return 2
    report = scan(root,manifest)
    print("Polyglot Fabric OK — {}: {} source files, {} detected language(s).".format(report["project"],report["files"],len(report["languages"])))
    return 0

def fmt(command, context):
    return [str(x).format(**context) for x in command]

def execute(step, root, label):
    cwd = (root / step.get("cwd",".")).resolve()
    env = os.environ.copy()
    env.update({str(k):str(v) for k,v in step.get("env",{}).items()})
    args = fmt(step["command"], {"root":str(root),"cwd":str(cwd)})
    print("[{}] $ {}".format(label," ".join(args)),flush=True)
    try:
        result = subprocess.run(args,cwd=cwd,env=env,timeout=step.get("timeout"),check=False)
        print("[{}] exit {}".format(label,result.returncode),flush=True)
        return result.returncode
    except FileNotFoundError:
        print("[{}] executable not found: {}".format(label,args[0]),file=sys.stderr)
        return 127
    except subprocess.TimeoutExpired:
        print("[{}] timed out".format(label),file=sys.stderr)
        return 124

def build(root, manifest, name, workers):
    targets = manifest.get("build",{}).get("targets",{})
    if name not in targets:
        print("Unknown target '{}'. Available: {}".format(name,", ".join(targets) or "none declared"),file=sys.stderr)
        return 2
    entry = targets[name]
    steps = entry.get("steps",[]) if isinstance(entry,dict) else entry
    pending = {str(s.get("id","step-"+str(i+1))):s for i,s in enumerate(steps)}
    status, failed = {}, False
    while pending:
        blocked = [k for k,s in pending.items() if any(d in status and status[d] != 0 for d in s.get("depends_on",[]))]
        for k in blocked:
            pending.pop(k); status[k] = 125; failed = True
            print("[{}] skipped: dependency failed".format(k))
        ready = [k for k,s in pending.items() if all(d in status and status[d] == 0 for d in s.get("depends_on",[]))]
        if not ready:
            if pending:
                print("Build graph has a cycle or unresolved dependency.",file=sys.stderr)
                return 2
            break
        batch = [(k,pending.pop(k)) for k in ready]
        with concurrent.futures.ThreadPoolExecutor(max_workers=max(1,workers)) as pool:
            futures = {pool.submit(execute,s,root,k):k for k,s in batch}
            for future in concurrent.futures.as_completed(futures):
                code = future.result(); status[futures[future]] = code
                failed = failed or code != 0
    return 1 if failed else 0

def run_services(root, manifest):
    services = manifest.get("services",[])
    if not services:
        print("No services declared. Add explicit entries to manifest.services; nothing starts automatically.")
        return 0
    procs, threads = [], []
    def pump(name, stream):
        for line in iter(stream.readline,""):
            print("[{}] {}".format(name,line.rstrip()),flush=True)
        stream.close()
    try:
        for service in services:
            name = service.get("name","service")
            cwd = (root / service.get("cwd",".")).resolve()
            env = os.environ.copy(); env.update({str(k):str(v) for k,v in service.get("env",{}).items()})
            command = fmt(service["command"],{"root":str(root),"cwd":str(cwd)})
            print("[fabric] starting {}: {}".format(name," ".join(command)),flush=True)
            proc = subprocess.Popen(command,cwd=cwd,env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,bufsize=1)
            procs.append((name,proc))
            t = threading.Thread(target=pump,args=(name,proc.stdout),daemon=True); t.start(); threads.append(t)
        print("[fabric] {} service(s) running concurrently; Ctrl+C stops the group.".format(len(procs)))
        while True:
            codes = [p.poll() for _,p in procs]
            if all(c is not None for c in codes):
                return 0 if all(c == 0 for c in codes) else 1
            if any(c not in (None,0) for c in codes):
                print("[fabric] a service failed; stopping the group.",file=sys.stderr); return 1
            time.sleep(.2)
    except KeyboardInterrupt:
        print("\n[fabric] stop requested"); return 130
    finally:
        for _,p in procs:
            if p.poll() is None: p.terminate()
        for _,p in procs:
            if p.poll() is None:
                try: p.wait(timeout=3)
                except subprocess.TimeoutExpired: p.kill()
        for t in threads: t.join(timeout=1)

def parse_poly(path):
    blocks, current, code = [], None, []
    for number,line in enumerate(path.read_text(encoding="utf-8").splitlines(),1):
        if current is None:
            if not line.strip() or line.lstrip().startswith("#"): continue
            match = HEADER.match(line)
            if not match: raise ValueError("{}:{}: expected %% language [name=block]".format(path,number))
            lang,name = match.groups()
            current = {"language":lang.lower(),"name":name or "{}-{}".format(lang.lower(),len(blocks)+1)}
            code = []
        elif line.strip() == "%% end":
            current["code"] = "\n".join(code) + "\n"; blocks.append(current); current = None
        else: code.append(line)
    if current is not None: raise ValueError("{}: missing %% end".format(path))
    if not blocks: raise ValueError("{}: no language blocks found".format(path))
    return blocks

def run_block(block, root, manifest, temp):
    lang,name = block["language"],block["name"]
    config = manifest.get("runtimes",{}).get(lang,RUNTIMES.get(lang))
    if not isinstance(config,dict):
        print("[{}] no runtime for '{}'; register runtimes.{} in manifest".format(name,lang,lang),file=sys.stderr)
        return 2
    src = temp / (name + POLY_EXT.get(lang,".txt"))
    src.write_text(block["code"],encoding="utf-8")
    binary = temp / (name + (".exe" if os.name == "nt" else ".bin"))
    ctx = {"root":str(root),"file":str(src),"binary":str(binary),"name":name,"workdir":str(temp)}
    try:
        if "compile" in config:
            command = fmt(config["compile"],ctx)
            print("[{}] compile: {}".format(name," ".join(command)),flush=True)
            result = subprocess.run(command,cwd=root,check=False)
            if result.returncode: return result.returncode
            command = fmt(config.get("run",["{binary}"]),ctx)
        else: command = fmt(config.get("command",[]),ctx)
        print("[{}] run: {}".format(name," ".join(command)),flush=True)
        return subprocess.run(command,cwd=root,check=False).returncode
    except FileNotFoundError:
        print("[{}] compiler/runtime not found".format(name),file=sys.stderr); return 127

def run_poly(path, root, manifest, workers):
    try: blocks = parse_poly(path)
    except (OSError,ValueError) as exc:
        print("ERROR:",exc,file=sys.stderr); return 2
    with tempfile.TemporaryDirectory(prefix="polyglot-fabric-") as tmp:
        with concurrent.futures.ThreadPoolExecutor(max_workers=max(1,workers)) as pool:
            futures = [pool.submit(run_block,b,root,manifest,Path(tmp)) for b in blocks]
            codes = [f.result() for f in futures]
    print("[fabric] {} block(s); {} succeeded.".format(len(codes),sum(c == 0 for c in codes)))
    return 0 if all(c == 0 for c in codes) else 1

def main():
    parser = argparse.ArgumentParser(description="Polyglot Fabric — concurrent languages, builds and services.")
    parser.add_argument("--manifest",type=Path,default=MANIFEST)
    parser.add_argument("--root",type=Path,default=ROOT)
    sub = parser.add_subparsers(dest="action",required=True)
    sub.add_parser("check")
    scan_parser = sub.add_parser("scan"); scan_parser.add_argument("--json",action="store_true")
    build_parser = sub.add_parser("build"); build_parser.add_argument("target",nargs="?",default="default"); build_parser.add_argument("--workers",type=int,default=4)
    sub.add_parser("run")
    poly_parser = sub.add_parser("poly"); poly_parser.add_argument("file",type=Path); poly_parser.add_argument("--workers",type=int,default=4)
    args = parser.parse_args(); root = args.root.resolve()
    try: manifest = load(args.manifest.resolve())
    except ValueError as exc: print("ERROR:",exc,file=sys.stderr); return 2
    if args.action == "check": return check(root,manifest)
    if args.action == "scan":
        report = scan(root,manifest)
        if args.json: print(json.dumps(report,ensure_ascii=False,indent=2))
        else:
            print("{}: {} file(s)".format(report["project"],report["files"]))
            for row in report["languages"]: print("- {}: {}".format(row["name"],row["files"]))
        return 0
    if args.action == "build": return build(root,manifest,args.target,args.workers)
    if args.action == "run": return run_services(root,manifest)
    if args.action == "poly":
        path = args.file if args.file.is_absolute() else root / args.file
        return run_poly(path.resolve(),root,manifest,args.workers)
    return 2

if __name__ == "__main__":
    raise SystemExit(main())
