#!/usr/bin/env python3
"""OmniLang Mesh: parallel polyglot task orchestration, not a universal compiler or sandbox."""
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
import xml.sax.saxutils
from pathlib import Path

SCHEMA = "vhs.polyglot-mesh-project.v1"
ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$")
HEADER = re.compile(r"^\s*%%\s+(.+?)\s*$")
PROFILES = {
    "python": (["python3", "python"], ".py", [["{tool}", "{source}"]]),
    "javascript": (["node"], ".mjs", [["{tool}", "{source}"]]),
    "typescript": (["tsx", "ts-node"], ".ts", [["{tool}", "{source}"]]),
    "c": (["clang", "gcc", "cc"], ".c", [["{tool}", "-std=c11", "{source}", "-o", "{output}"], ["{output}"]]),
    "cpp": (["clang++", "g++", "c++"], ".cpp", [["{tool}", "-std=c++20", "{source}", "-o", "{output}"], ["{output}"]]),
    "rust": (["rustc"], ".rs", [["{tool}", "{source}", "-o", "{output}"], ["{output}"]]),
    "go": (["go"], ".go", [["{tool}", "run", "{source}"]]),
    "java": (["javac"], ".java", [["{tool}", "-d", "{workdir}", "{source}"], ["java", "-cp", "{workdir}", "Main"]]),
    "csharp": (["dotnet"], ".cs", [["{tool}", "run", "--project", "{project}", "-c", "Release"]]),
    "swift": (["swift"], ".swift", [["{tool}", "{source}"]]),
    "kotlin": (["kotlinc"], ".kt", [["{tool}", "{source}", "-include-runtime", "-d", "{output}.jar"], ["java", "-jar", "{output}.jar"]]),
    "lua": (["lua"], ".lua", [["{tool}", "{source}"]]),
    "ruby": (["ruby"], ".rb", [["{tool}", "{source}"]]),
    "php": (["php"], ".php", [["{tool}", "{source}"]]),
    "perl": (["perl"], ".pl", [["{tool}", "{source}"]]),
    "bash": (["bash"], ".sh", [["{tool}", "{source}"]]),
    "powershell": (["pwsh", "powershell"], ".ps1", [["{tool}", "-NoProfile", "-File", "{source}"]]),
    "fortran": (["gfortran"], ".f90", [["{tool}", "{source}", "-o", "{output}"], ["{output}"]]),
    "haskell": (["runghc", "runhaskell"], ".hs", [["{tool}", "{source}"]]),
    "ocaml": (["ocaml"], ".ml", [["{tool}", "{source}"]]),
    "erlang": (["escript"], ".escript", [["{tool}", "{source}"]]),
    "elixir": (["elixir"], ".exs", [["{tool}", "{source}"]]),
    "dart": (["dart"], ".dart", [["{tool}", "{source}"]]),
    "scala": (["scala"], ".scala", [["{tool}", "{source}"]]),
    "julia": (["julia"], ".jl", [["{tool}", "{source}"]]),
    "nim": (["nim"], ".nim", [["{tool}", "r", "{source}"]]),
    "zig": (["zig"], ".zig", [["{tool}", "run", "{source}"]]),
    "d": (["ldc2", "dmd"], ".d", [["{tool}", "{source}", "-of={output}"], ["{output}"]]),
    "reaper": (["reaper"], ".rpr", [["{tool}", "{source}"]]),
    "pytyliki": (["pytyliki"], ".ptl", [["{tool}", "{source}"]]),
}
ALIASES = {"py":"python","js":"javascript","mjs":"javascript","ts":"typescript","c++":"cpp","cs":"csharp","c#":"csharp","sh":"bash","rpr":"reaper","ptl":"pytyliki","f90":"fortran","hs":"haskell","ex":"elixir"}

class MeshError(ValueError):
    pass

def language(name: str, custom: bool = False) -> str:
    value = ALIASES.get(name.strip().casefold(), name.strip().casefold())
    if value not in PROFILES and not (custom and ID.fullmatch(value)):
        raise MeshError(f"unknown language adapter: {name}; add a profile or supply argv")
    return value

def safe_path(root: Path, raw: str, label: str) -> Path:
    p = Path(raw)
    if p.is_absolute() or ".." in p.parts:
        raise MeshError(f"{label} must be workspace-relative")
    cur = root
    for part in p.parts:
        cur = cur / part
        if cur.is_symlink():
            raise MeshError(f"{label} cannot traverse symlinks")
    result = cur.resolve()
    try:
        result.relative_to(root.resolve())
    except ValueError as exc:
        raise MeshError(f"{label} escapes workspace") from exc
    return result

def check_graph(tasks: list[dict]) -> None:
    ids = [t["id"] for t in tasks]
    if len(ids) != len(set(ids)):
        raise MeshError("task ids must be unique")
    known = set(ids)
    for t in tasks:
        if any(d not in known for d in t["after"]):
            raise MeshError(f"unknown dependency in task {t['id']}")
        if t["id"] in t["after"]:
            raise MeshError(f"task {t['id']} cannot depend on itself")
    deps = {t["id"]: set(t["after"]) for t in tasks}
    ready = [k for k, v in deps.items() if not v]
    seen = 0
    while ready:
        current = ready.pop()
        seen += 1
        for key in deps:
            if current in deps[key]:
                deps[key].remove(current)
                if not deps[key]:
                    ready.append(key)
    if seen != len(tasks):
        raise MeshError("dependency graph contains a cycle")

def parse_poly(path: Path) -> tuple[Path, list[dict]]:
    if path.expanduser().is_symlink():
        raise MeshError("mixed source cannot be a symlink")
    source_path = path.expanduser().resolve()
    if not source_path.is_file() or source_path.stat().st_size > 1_000_000:
        raise MeshError("mixed source must be a regular file no larger than 1 MiB")
    root = source_path.parent
    tasks, current, body = [], None, []
    def finish():
        nonlocal current, body
        if current is None:
            return
        lang = language(current["language"])
        task_id = current.get("id", f"block-{len(tasks)+1}")
        if not ID.fullmatch(task_id):
            raise MeshError(f"invalid block id: {task_id}")
        after = [x for x in current.get("after", "").split(",") if x]
        timeout = int(current.get("timeout", "120"))
        if not 1 <= timeout <= 600:
            raise MeshError("timeout must be 1..600 seconds")
        tasks.append({"id":task_id,"language_id":lang,"after":after,"source_text":"\n".join(body),"cwd":root,"timeout":timeout,"order":len(tasks)})
        current, body = None, []
    for no, line in enumerate(source_path.read_text(encoding="utf-8").splitlines(), 1):
        m = HEADER.match(line)
        if m:
            finish()
            words = shlex.split(m.group(1))
            if not words:
                raise MeshError(f"empty block header on line {no}")
            attrs = {}
            for word in words[1:]:
                if "=" not in word:
                    raise MeshError(f"expected key=value on line {no}")
                k, v = word.split("=", 1)
                if k not in {"id","after","timeout"} or not v or k in attrs:
                    raise MeshError(f"invalid block attribute on line {no}: {k}")
                attrs[k] = v
            current = {"language":words[0], **attrs}
        elif current is None:
            if line.strip():
                raise MeshError(f"file must start with a %% language block (line {no})")
        else:
            body.append(line)
    finish()
    if not tasks or len(tasks) > 128:
        raise MeshError("mixed file must contain 1..128 language blocks")
    check_graph(tasks)
    return root, tasks

def load_manifest(path: Path) -> tuple[Path, list[dict], int]:
    if path.expanduser().is_symlink():
        raise MeshError("manifest cannot be a symlink")
    p = path.expanduser().resolve()
    if not p.is_file() or p.stat().st_size > 1_048_576:
        raise MeshError("manifest must be a regular file no larger than 1 MiB")
    root = p.parent.parent if p.parent.name == "polyglot-mesh" else p.parent
    data = json.loads(p.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or data.get("schema") != SCHEMA or not ID.fullmatch(str(data.get("project_id",""))):
        raise MeshError(f"invalid project manifest; expected {SCHEMA}")
    policy = data.get("execution_policy", {})
    if policy.get("default_mode","inspect") != "inspect" or policy.get("require_consent",True) is not True:
        raise MeshError("manifest must default to inspect and require explicit consent")
    if policy.get("network","not_isolated") != "not_isolated" or policy.get("filesystem","host_user") != "host_user":
        raise MeshError("incorrect execution boundary declaration")
    parallelism = data.get("parallelism",0)
    if not isinstance(parallelism,int) or isinstance(parallelism,bool) or not 0 <= parallelism <= 64:
        raise MeshError("parallelism must be 0..64 (0=auto)")
    raw = data.get("tasks",[])
    if not isinstance(raw,list) or len(raw)>256:
        raise MeshError("tasks must be an array with at most 256 entries")
    tasks=[]
    for i,item in enumerate(raw):
        if not isinstance(item,dict):
            raise MeshError(f"tasks[{i}] must be an object")
        tid=item.get("id")
        argv=item.get("argv",[])
        if not isinstance(tid,str) or not ID.fullmatch(tid):
            raise MeshError(f"invalid task id at index {i}")
        if not isinstance(argv,list) or any(not isinstance(x,str) or not x for x in argv):
            raise MeshError(f"tasks[{i}].argv must be an array of strings")
        lang=language(str(item.get("language_id","")),custom=bool(argv))
        after=item.get("after",[])
        if not isinstance(after,list) or any(not isinstance(x,str) or not ID.fullmatch(x) for x in after):
            raise MeshError(f"tasks[{i}].after must be task ids")
        timeout=item.get("timeout_seconds",120)
        if not isinstance(timeout,int) or isinstance(timeout,bool) or not 1<=timeout<=600:
            raise MeshError(f"tasks[{i}].timeout_seconds must be 1..600")
        src=item.get("source")
        source=safe_path(root,src,f"tasks[{i}].source") if src is not None else None
        if source is not None and not source.is_file():
            raise MeshError(f"source file does not exist: {src}")
        if not argv and source is None:
            raise MeshError(f"task {tid} needs source or argv")
        cwd=safe_path(root,item.get("cwd","."),f"tasks[{i}].cwd")
        if not cwd.is_dir():
            raise MeshError(f"task working directory does not exist: {cwd}")
        tasks.append({"id":tid,"language_id":lang,"after":after,"source":source,"argv":argv,"cwd":cwd,"timeout":timeout,"order":i})
    check_graph(tasks)
    return root,tasks,parallelism

def discover(lang: str) -> str:
    if lang not in PROFILES:
        raise MeshError(f"custom language {lang} requires an explicit argv adapter")
    for binary in PROFILES[lang][0]:
        found=shutil.which(binary)
        if found:
            return found
    raise MeshError(f"toolchain not installed for {lang}; tried {', '.join(PROFILES[lang][0])}")

def run_task(task: dict, root: Path, session: Path) -> dict:
    start=time.monotonic()
    work=session/task["id"]
    work.mkdir(parents=True,exist_ok=False)
    lang=task["language_id"]
    src=task.get("source")
    if src is None and "source_text" in task:
        ext=PROFILES[lang][1]
        name="Main.java" if lang=="java" else "Program.cs" if lang=="csharp" else "source"+ext
        src=work/name
        src.write_text(task["source_text"]+"\n",encoding="utf-8")
    out=work/("program.exe" if os.name=="nt" else "program")
    project=work/"MeshRunner.csproj"
    try:
        if task.get("argv"):
            templates=[task["argv"]]
            tool=""
        else:
            tool=discover(lang)
            templates=PROFILES[lang][2]
        if lang=="csharp" and src is not None and not task.get("argv"):
            include=xml.sax.saxutils.quoteattr(str(src))
            project.write_text('<Project Sdk="Microsoft.NET.Sdk"><PropertyGroup><OutputType>Exe</OutputType><TargetFramework>net8.0</TargetFramework><ImplicitUsings>enable</ImplicitUsings><EnableDefaultCompileItems>false</EnableDefaultCompileItems></PropertyGroup><ItemGroup><Compile Include='+include+' /></ItemGroup></Project>',encoding="utf-8")
        values={"tool":tool,"source":str(src or ""),"output":str(out),"workdir":str(work),"root":str(task.get("cwd") or root),"project":str(project),"artifacts":str(session/"artifacts")}
        (session/"artifacts").mkdir(exist_ok=True)
        commands=[]
        for template in templates:
            command=[]
            for item in template:
                value=item
                for k,v in values.items():
                    value=value.replace("{"+k+"}",v)
                command.append(value)
            commands.append(command)
        stdout=[]; stderr=[]
        for index,command in enumerate(commands,1):
            result=subprocess.run(command,cwd=str(task.get("cwd") or root),env={k:v for k,v in os.environ.items() if k in {"PATH","HOME","TMPDIR","TMP","TEMP","SYSTEMROOT","WINDIR","USERPROFILE"}},shell=False,text=True,encoding="utf-8",errors="replace",stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=task["timeout"],check=False)
            stdout.append(result.stdout); stderr.append(result.stderr)
            if result.returncode:
                return {"id":task["id"],"language_id":lang,"status":"failed","exit_code":result.returncode,"stage":index,"stdout":"".join(stdout),"stderr":"".join(stderr),"duration_ms":round((time.monotonic()-start)*1000)}
        return {"id":task["id"],"language_id":lang,"status":"passed","exit_code":0,"stdout":"".join(stdout),"stderr":"".join(stderr),"duration_ms":round((time.monotonic()-start)*1000)}
    except FileNotFoundError as e:
        return {"id":task["id"],"language_id":lang,"status":"unavailable","exit_code":None,"stdout":"","stderr":str(e),"duration_ms":round((time.monotonic()-start)*1000)}
    except MeshError as e:
        status="unavailable" if "toolchain not installed" in str(e) else "failed"
        return {"id":task["id"],"language_id":lang,"status":status,"exit_code":None,"stdout":"","stderr":str(e),"duration_ms":round((time.monotonic()-start)*1000)}
    except (OSError,subprocess.TimeoutExpired) as e:
        return {"id":task["id"],"language_id":lang,"status":"failed","exit_code":None,"stdout":"","stderr":str(e),"duration_ms":round((time.monotonic()-start)*1000)}

def schedule(tasks: list[dict],root: Path,parallelism: int=0) -> dict:
    check_graph(tasks)
    if not tasks:
        return {"schema":"vhs.polyglot-mesh-report.v1","status":"empty","parallelism":0,"results":[]}
    workers=min(parallelism or min(32,max(1,os.cpu_count() or 1)),len(tasks))
    pending={t["id"]:t for t in tasks}; done={}; active={}
    session=Path(tempfile.mkdtemp(prefix="omnilang-mesh-"))
    try:
        with concurrent.futures.ThreadPoolExecutor(max_workers=workers,thread_name_prefix="omni") as pool:
            while pending or active:
                for key,task in list(pending.items()):
                    if any(dep in done and done[dep]["status"]!="passed" for dep in task["after"]):
                        done[key]={"id":key,"language_id":task["language_id"],"status":"skipped","exit_code":None,"stdout":"","stderr":"dependency did not pass","duration_ms":0}
                        pending.pop(key)
                for key,task in list(pending.items()):
                    if len(active)>=workers:
                        break
                    if all(dep in done and done[dep]["status"]=="passed" for dep in task["after"]):
                        active[pool.submit(run_task,task,root,session)]=task
                        pending.pop(key)
                if active:
                    finished,_=concurrent.futures.wait(active,return_when=concurrent.futures.FIRST_COMPLETED)
                    for future in finished:
                        task=active.pop(future)
                        try: done[task["id"]]=future.result()
                        except Exception as e: done[task["id"]]={"id":task["id"],"language_id":task["language_id"],"status":"failed","exit_code":None,"stdout":"","stderr":str(e),"duration_ms":0}
                elif pending:
                    raise MeshError("scheduler cannot progress; dependency graph is blocked")
    finally:
        shutil.rmtree(session,ignore_errors=True)
    results=[done[t["id"]] for t in sorted(tasks,key=lambda x:x["order"])]
    return {"schema":"vhs.polyglot-mesh-report.v1","status":"passed" if all(r["status"]=="passed" for r in results) else "failed","parallelism":workers,"results":results}

def self_test() -> int:
    with tempfile.TemporaryDirectory(prefix="omni-test-") as d:
        root=Path(d)
        tasks=[{"id":"a","language_id":"python","after":[],"source_text":"print('A')","cwd":root,"timeout":10,"order":0},{"id":"b","language_id":"python","after":[],"source_text":"print('B')","cwd":root,"timeout":10,"order":1},{"id":"c","language_id":"python","after":["a","b"],"source_text":"print('C')","cwd":root,"timeout":10,"order":2}]
        report=schedule(tasks,root,2)
        if report["status"]!="passed" or [r["stdout"].strip() for r in report["results"]]!=["A","B","C"]:
            print(json.dumps(report,indent=2),file=sys.stderr); return 1
        sample=root/"mixed.poly"
        sample.write_text("%% python id=first\nprint(1)\n%% python id=second after=first\nprint(2)\n",encoding="utf-8")
        _,parsed=parse_poly(sample)
        if [t["id"] for t in parsed]!=["first","second"]:
            return 1
        try: check_graph([{"id":"x","after":["y"]},{"id":"y","after":["x"]}])
        except MeshError: pass
        else: return 1
    print("OmniLang Mesh self-test: passed")
    return 0

def main() -> int:
    parser=argparse.ArgumentParser(description=__doc__)
    sub=parser.add_subparsers(dest="cmd",required=True)
    sub.add_parser("doctor")
    sub.add_parser("self-test")
    check=sub.add_parser("check"); check.add_argument("path",type=Path)
    run=sub.add_parser("run"); run.add_argument("path",type=Path); run.add_argument("--execute",action="store_true"); run.add_argument("--consent",action="store_true"); run.add_argument("--parallelism",type=int,default=0); run.add_argument("--json",action="store_true")
    args=parser.parse_args()
    try:
        if args.cmd=="doctor":
            for lang,(bins,_,_) in PROFILES.items():
                found=next((shutil.which(x) for x in bins if shutil.which(x)),None)
                print(("[+]" if found else "[-]")+f" {lang:14} {found or 'not installed'}")
            return 0
        if args.cmd=="self-test": return self_test()
        if args.cmd=="check":
            if args.path.suffix.lower() in {".poly",".vpoly"}:
                _,tasks=parse_poly(args.path); print(f"valid mixed source: {len(tasks)} blocks; parallel unless after= is declared")
            else:
                _,tasks,workers=load_manifest(args.path); print(f"valid manifest: {len(tasks)} tasks; parallelism={workers or 'auto'}")
            return 0
        if not (args.execute and args.consent):
            parser.error("run requires both --execute and --consent; use check or doctor for non-executing inspection")
        if not 0<=args.parallelism<=64:
            parser.error("--parallelism must be 0..64")
        if args.path.suffix.lower() in {".poly",".vpoly"}:
            root,tasks=parse_poly(args.path); workers=args.parallelism
        else:
            root,tasks,configured=load_manifest(args.path); workers=args.parallelism or configured
        report=schedule(tasks,root,workers)
        if args.json:
            print(json.dumps(report,ensure_ascii=False,indent=2))
        else:
            print(f"OmniLang Mesh: {report['status']} ({report['parallelism']} workers)")
            for result in report["results"]:
                print(f"{result['status']:<11} {result['id']:<20} {result['language_id']:<12} {result['duration_ms']} ms")
                if result["stdout"]:
                    print(result["stdout"],end="" if result["stdout"].endswith("\\n") else "\\n")
                if result["stderr"]:
                    print(result["stderr"],file=sys.stderr,end="" if result["stderr"].endswith("\\n") else "\\n")
        return 0 if report["status"] in {"passed","empty"} else 1
    except (MeshError,OSError,UnicodeError,ValueError) as e:
        print(f"omnilang-mesh: {e}",file=sys.stderr); return 2

if __name__=="__main__":
    raise SystemExit(main())
