#!/usr/bin/env python3
"""Polyglot Loom: dependency-aware parallel builds and supervised services."""
from __future__ import annotations
import argparse
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
import time
from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, wait
from pathlib import Path, PureWindowsPath

SCHEMA = "vhs.polyglot-loom.v1"
ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.:-]{0,95}$")
EXT = {"c":".c","c11":".c","cpp":".cpp","cpp17":".cpp","rust":".rs","python":".py","py":".py","javascript":".mjs","js":".mjs","typescript":".ts","ts":".ts","go":".go","lua":".lua","ruby":".rb","php":".php","perl":".pl","bash":".sh","sh":".sh","csharp":".cs","cs":".cs","java":".java","swift":".swift","kotlin":".kt","qml":".qml","glsl":".glsl","reaper":".rpr"}
RUN = {"python":[sys.executable,"{file}"],"py":[sys.executable,"{file}"],"javascript":["node","{file}"],"js":["node","{file}"],"typescript":["tsx","{file}"],"ts":["tsx","{file}"],"go":["go","run","{file}"],"lua":["lua","{file}"],"ruby":["ruby","{file}"],"php":["php","{file}"],"perl":["perl","{file}"],"bash":["bash","{file}"],"sh":["sh","{file}"],"java":["java","{file}"],"swift":["swift","{file}"],"kotlin":["kotlin","{file}"]}
BUILD = {"c":["cc","-std=c11","{file}","-o","{artifact}"],"c11":["cc","-std=c11","{file}","-o","{artifact}"],"cpp":["c++","-std=c++17","{file}","-o","{artifact}"],"cpp17":["c++","-std=c++17","{file}","-o","{artifact}"],"rust":["rustc","--edition=2021","{file}","-o","{artifact}"]}

class LoomError(Exception):
    pass

def safe_rel(value, label):
    p, w = Path(value), PureWindowsPath(value)
    if p.is_absolute() or w.is_absolute() or w.drive or ".." in p.parts or ".." in w.parts:
        raise LoomError(f"{label}: unsafe relative path {value!r}")
    return p

def parse_source(path):
    lines = Path(path).read_text(encoding="utf-8").splitlines(keepends=True)
    modules, active, body, seen = [], None, [], set()
    for number, line in enumerate(lines, 1):
        marker = line.strip()
        if active is None:
            if marker.startswith("%%module"):
                try:
                    tokens = shlex.split(marker[len("%%module"):].strip())
                except ValueError as exc:
                    raise LoomError(f"line {number}: {exc}") from exc
                active = {}
                for token in tokens:
                    if "=" not in token:
                        raise LoomError(f"line {number}: expected key=value")
                    key, value = token.split("=", 1)
                    if key in active:
                        raise LoomError(f"line {number}: duplicate key {key}")
                    active[key] = value
                if "lang" in active and "language" not in active:
                    active["language"] = active.pop("lang")
                for key in ("id", "language", "file"):
                    if not active.get(key):
                        raise LoomError(f"line {number}: module requires {key}=...")
                if not ID.fullmatch(active["id"]) or active["id"] in seen:
                    raise LoomError(f"line {number}: invalid or duplicate module id")
                seen.add(active["id"])
                body = []
            elif marker and not marker.startswith("#"):
                raise LoomError(f"line {number}: expected %%module or comment")
        elif marker == "%%end":
            if not body:
                raise LoomError(f"module {active['id']} is empty")
            active["source_text"] = "".join(body)
            active["depends_on"] = [x for x in active.get("depends", "").split(",") if x]
            modules.append(active)
            active, body = None, []
        elif marker.startswith("%%module"):
            raise LoomError(f"line {number}: nested module; close with %%end")
        else:
            body.append(line)
    if active is not None:
        raise LoomError(f"module {active['id']} is missing %%end")
    if not modules:
        raise LoomError("no %%module blocks found")
    return modules

def expand(command, root, source, artifact, output):
    values = {"{root}":str(root.resolve()),"{file}":str(source.resolve()),"{artifact}":str(artifact.resolve()),"{out}":str(output.resolve())}
    result = []
    for part in command:
        for key, value in values.items():
            part = part.replace(key, value)
        result.append(part)
    return result

def split_source(source, output):
    source, output = Path(source).resolve(), Path(output).resolve()
    output.mkdir(parents=True, exist_ok=True)
    modules = parse_source(source)
    ids = {m["id"] for m in modules}
    tasks, run_ids, build_ids, metadata = [], {}, {}, []
    for module in modules:
        lang = module["language"].lower()
        unknown = sorted(set(module["depends_on"]) - ids)
        if unknown:
            raise LoomError(f"{module['id']} has unknown dependencies: {unknown}")
        rel = safe_rel(module["file"], "module file")
        if not rel.suffix:
            rel = rel.with_suffix(EXT.get(lang, ".src"))
        src = (output / rel).resolve()
        try:
            src.relative_to(output)
        except ValueError as exc:
            raise LoomError(f"module path escapes output: {rel}") from exc
        src.parent.mkdir(parents=True, exist_ok=True)
        src.write_text(module["source_text"], encoding="utf-8")
        artifact = output / safe_rel(module.get("artifact", f"bin/{module['id']}"), "artifact")
        if os.name == "nt" and not artifact.suffix:
            artifact = artifact.with_suffix(".exe")
        artifact.parent.mkdir(parents=True, exist_ok=True)
        build_text, run_text = module.get("build"), module.get("run")
        if build_text or lang in BUILD:
            command = shlex.split(build_text) if build_text else BUILD[lang]
            build_id = f"{module['id']}:build"
            build_ids[module["id"]] = build_id
            tasks.append({"id":build_id,"language":lang,"phase":"build","command":expand(command,output,src,artifact,output),"cwd":".","depends_on":[]})
            command = shlex.split(run_text) if run_text else [str(artifact)]
            run_ids[module["id"]] = module["id"]
            tasks.append({"id":module["id"],"language":lang,"phase":"run","mode":module.get("mode","task"),"command":expand(command,output,src,artifact,output),"cwd":".","depends_on":[build_id]})
        elif run_text or lang in RUN:
            command = shlex.split(run_text) if run_text else RUN[lang]
            run_ids[module["id"]] = module["id"]
            tasks.append({"id":module["id"],"language":lang,"phase":"run","mode":module.get("mode","task"),"command":expand(command,output,src,artifact,output),"cwd":".","depends_on":[]})
        else:
            run_ids[module["id"]] = ""
        metadata.append({"id":module["id"],"language":lang,"file":str(src),"depends_on":module["depends_on"]})
    by_id = {t["id"]:t for t in tasks}
    for module in modules:
        build_id = build_ids.get(module["id"])
        if build_id:
            for dep in module["depends_on"]:
                if dep in build_ids:
                    by_id[build_id]["depends_on"].append(build_ids[dep])
        run_id = run_ids.get(module["id"])
        if run_id:
            for dep in module["depends_on"]:
                edge = run_ids.get(dep) or build_ids.get(dep)
                if not edge:
                    raise LoomError(f"{module['id']} depends on {dep}, which has no executable task")
                by_id[run_id]["depends_on"].append(edge)
            by_id[run_id]["depends_on"] = list(dict.fromkeys(by_id[run_id]["depends_on"]))
    manifest = {"schema":SCHEMA,"version":"1.0.0","project":source.stem,"root":".","max_parallel":0,"fail_fast":True,"modules":metadata,"tasks":tasks}
    target = output / "loom.json"
    target.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    return target

def validate(manifest):
    if manifest.get("schema") != SCHEMA:
        raise LoomError(f"unsupported schema; expected {SCHEMA}")
    tasks = manifest.get("tasks")
    if not isinstance(tasks, list) or not all(isinstance(t,dict) for t in tasks):
        raise LoomError("manifest.tasks must be an array of objects")
    ids = [t.get("id") for t in tasks]
    if len(ids) != len(set(ids)):
        raise LoomError("task IDs must be unique")
    by_id = {t["id"]:t for t in tasks}
    for task in tasks:
        tid, command, deps = task.get("id",""), task.get("command"), task.get("depends_on",[])
        if not isinstance(tid,str) or not ID.fullmatch(tid):
            raise LoomError(f"invalid task ID: {tid!r}")
        if not isinstance(command,list) or not command or not all(isinstance(x,str) for x in command):
            raise LoomError(f"task {tid}: command must be a non-empty string array")
        if not isinstance(deps,list) or not all(isinstance(x,str) for x in deps):
            raise LoomError(f"task {tid}: depends_on must be an array")
        if any(x not in by_id for x in deps) or tid in deps:
            raise LoomError(f"task {tid}: unknown or self dependency")
        if task.get("mode","task") not in ("task","service"):
            raise LoomError(f"task {tid}: mode must be task or service")
    incoming = {t["id"]:set(t.get("depends_on",[])) for t in tasks}
    ready, order = [k for k,v in incoming.items() if not v], []
    while ready:
        current = ready.pop(0)
        order.append(current)
        for key in incoming:
            if current in incoming[key]:
                incoming[key].remove(current)
                if not incoming[key] and key not in order and key not in ready:
                    ready.append(key)
    if len(order) != len(tasks):
        raise LoomError("dependency cycle detected")
    return order

def load_manifest(path):
    path = Path(path)
    manifest = json.loads(path.read_text(encoding="utf-8"))
    validate(manifest)
    root = Path(str(manifest.get("root",".")))
    win = PureWindowsPath(str(root))
    if root.is_absolute() or win.is_absolute() or win.drive:
        raise LoomError("manifest root must be relative")
    return manifest, (path.parent / root).resolve()

def selected_tasks(tasks, phase):
    by_id = {t["id"]:t for t in tasks}
    chosen = {t["id"] for t in tasks if phase == "all" or t.get("phase","run") == phase}
    stack = list(chosen)
    while stack:
        for dep in by_id[stack.pop()].get("depends_on",[]):
            if dep not in chosen:
                chosen.add(dep)
                stack.append(dep)
    return [t for t in tasks if t["id"] in chosen]

def execute(task, root, output):
    command = []
    for part in task["command"]:
        for key, value in (("{root}",str(root)),("{out}",str(output)),("{task}",task["id"])):
            part = part.replace(key,value)
        command.append(part)
    if not shutil.which(command[0]) and not Path(command[0]).exists():
        return 127,"",f"executable not found: {command[0]}",0.0
    cwd = (root / safe_rel(str(task.get("cwd",".")), "cwd")).resolve()
    try:
        cwd.relative_to(root.resolve())
    except ValueError:
        return 2,"","cwd escapes project root",0.0
    env = os.environ.copy()
    for key,value in task.get("env",{}).items():
        if not isinstance(key,str) or not isinstance(value,(str,int,float,bool)):
            return 2,"","environment values must be scalar",0.0
        env[key] = str(value)
    started = time.monotonic()
    try:
        result = subprocess.run(command,cwd=cwd,env=env,text=True,capture_output=True,timeout=task.get("timeout_seconds"),check=False)
        return result.returncode,result.stdout,result.stderr,time.monotonic()-started
    except subprocess.TimeoutExpired as exc:
        return 124,exc.stdout or "",(exc.stderr or "")+"\nTask timed out",time.monotonic()-started
    except OSError as exc:
        return 126,"",str(exc),time.monotonic()-started

def run_manifest(path, phase="all", jobs=None):
    manifest, root = load_manifest(path)
    tasks = selected_tasks(manifest["tasks"], phase)
    if not tasks:
        print(f"Polyglot Loom: no {phase} tasks selected")
        return 0
    output = (Path(path).parent / manifest.get("output_dir","build/polyglot")).resolve()
    output.mkdir(parents=True, exist_ok=True)
    limit = jobs or int(manifest.get("max_parallel",0) or 0) or min(32,os.cpu_count() or 1)
    if limit < 1:
        raise LoomError("parallel job limit must be positive")
    pending, running, status = {t["id"]:t for t in tasks}, {}, {}
    failures, fail_fast = 0, bool(manifest.get("fail_fast",True))
    print(f"Polyglot Loom: {len(tasks)} task(s), parallelism={limit}")
    with ThreadPoolExecutor(max_workers=limit) as pool:
        while pending or running:
            progress = False
            for tid, task in list(pending.items()):
                deps = task.get("depends_on",[])
                if any(d in status and status[d] != "ok" for d in deps):
                    status[tid] = "skip"; pending.pop(tid); print(f"[skip] {tid}: dependency failed"); progress = True
                elif fail_fast and failures:
                    status[tid] = "skip"; pending.pop(tid); progress = True
                elif all(status.get(d) == "ok" for d in deps) and len(running) < limit:
                    running[pool.submit(execute,task,root,output)] = tid
                    pending.pop(tid); progress = True
            if running:
                done,_ = wait(running,return_when=FIRST_COMPLETED)
                for future in done:
                    tid = running.pop(future)
                    code,stdout,stderr,elapsed = future.result()
                    if stdout: print(stdout,end="" if stdout.endswith("\n") else "\n")
                    if stderr: print(stderr,file=sys.stderr,end="" if stderr.endswith("\n") else "\n")
                    status[tid] = "ok" if code == 0 else "failed"
                    if code:
                        failures += 1; print(f"[fail] {tid}: exit={code}",file=sys.stderr)
                    else:
                        print(f"[ok] {tid} ({elapsed:.2f}s)")
            elif pending and not progress:
                raise LoomError("scheduler stalled")
    skipped = sum(v == "skip" for v in status.values())
    print(f"Polyglot Loom: {len(status)-skipped-failures} passed, {failures} failed, {skipped} skipped")
    return 1 if failures else 0

def up_services(path):
    manifest, root = load_manifest(path)
    tasks = manifest["tasks"]
    by_id = {t["id"]:t for t in tasks}
    services = {t["id"] for t in tasks if t.get("mode") == "service"}
    if not services:
        print("Polyglot Loom: no services defined")
        return 0
    needed, stack = set(services), list(services)
    while stack:
        for dep in by_id[stack.pop()].get("depends_on",[]):
            if dep not in needed:
                needed.add(dep); stack.append(dep)
    order = [x for x in validate(manifest) if x in needed]
    output = (Path(path).parent / manifest.get("output_dir","build/polyglot")).resolve()
    output.mkdir(parents=True,exist_ok=True)
    running = {}
    def stop():
        for item in running.values():
            if item["process"].poll() is None: item["process"].terminate()
        for item in running.values():
            try: item["process"].wait(timeout=4)
            except subprocess.TimeoutExpired: item["process"].kill()
    try:
        for tid in order:
            task = by_id[tid]
            if task.get("mode") == "service":
                command = [x.replace("{root}",str(root)).replace("{out}",str(output)).replace("{task}",tid) for x in task["command"]]
                cwd = (root / safe_rel(str(task.get("cwd",".")),"service cwd")).resolve()
                cwd.relative_to(root.resolve())
                env = {**os.environ,**{str(k):str(v) for k,v in task.get("env",{}).items()}}
                if not shutil.which(command[0]) and not Path(command[0]).exists(): raise LoomError(f"service {tid}: executable not found")
                process = subprocess.Popen(command,cwd=cwd,env=env,text=True)
                running[tid] = {"task":task,"process":process,"restarts":0}
                print(f"[up] {tid} pid={process.pid}")
            else:
                code,stdout,stderr,_ = execute(task,root,output)
                if stdout: print(stdout,end="")
                if stderr: print(stderr,file=sys.stderr)
                if code: raise LoomError(f"prerequisite {tid} failed with exit {code}")
        while running:
            for tid,item in running.items():
                code = item["process"].poll()
                if code is None: continue
                task, policy, maximum = item["task"], item["task"].get("restart","on-failure"), int(item["task"].get("max_restarts",5))
                retry = policy == "always" or (policy == "on-failure" and code != 0)
                if not retry or item["restarts"] >= maximum: raise LoomError(f"service {tid} exited with code {code}")
                item["restarts"] += 1
                time.sleep(max(0,float(task.get("restart_delay_seconds",1))))
                command = [x.replace("{root}",str(root)).replace("{out}",str(output)).replace("{task}",tid) for x in task["command"]]
                item["process"] = subprocess.Popen(command,cwd=root / safe_rel(str(task.get("cwd",".")),"service cwd"),env={**os.environ,**{str(k):str(v) for k,v in task.get("env",{}).items()}},text=True)
                print(f"[restart] {tid}: {item['restarts']}/{maximum}")
            time.sleep(.25)
    except KeyboardInterrupt:
        print("\nPolyglot Loom: stopping services"); stop(); return 130
    except Exception:
        stop(); raise
    return 0

def main(argv=None):
    parser = argparse.ArgumentParser(prog="loom",description="Parallel polyglot build/runtime fabric")
    sub = parser.add_subparsers(dest="action",required=True)
    split = sub.add_parser("split"); split.add_argument("source"); split.add_argument("--out",default="build/polyglot/generated")
    split.set_defaults(func=lambda a: print(f"Polyglot Loom: manifest={split_source(a.source,a.out)}") or 0)
    for name, phase in (("validate","validate"),("build","build"),("run","run"),("all","all"),("up","up")):
        command = sub.add_parser(name); command.add_argument("manifest")
        if name in ("build","run","all"): command.add_argument("--jobs",type=int)
        if name == "up": command.set_defaults(func=lambda a:up_services(a.manifest))
        elif name == "validate": command.set_defaults(func=lambda a:validate_command(a.manifest))
        else: command.set_defaults(func=lambda a,p=phase:run_manifest(a.manifest,p,a.jobs))
    args = parser.parse_args(argv)
    try: return int(args.func(args))
    except (LoomError,OSError,ValueError,TypeError,KeyError,json.JSONDecodeError) as exc:
        print(f"Polyglot Loom error: {exc}",file=sys.stderr); return 2

def validate_command(path):
    manifest,_ = load_manifest(path)
    print(f"Polyglot Loom: valid manifest ({len(manifest['tasks'])} tasks)")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
