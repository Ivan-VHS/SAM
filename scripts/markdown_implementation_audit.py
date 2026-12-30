#!/usr/bin/env python3
"""Audit every Markdown document in a portfolio of checked-out repositories."""
from __future__ import annotations
import argparse, csv, hashlib, json, re
from collections import Counter, defaultdict
from pathlib import Path

EXCLUDED={".git","node_modules",".venv","venv","__pycache__","target","build","dist",".next"}
SUFFIXES={".md",".markdown",".mdown"}
NORMATIVE=re.compile(r"\b(MUST(?: NOT)?|SHALL(?: NOT)?|REQUIRED|REQUIREMENT|SHOULD|NEVER|ALWAYS|GIVEN|WHEN|THEN|ACCEPTANCE CRITERIA)\b",re.I)
CHECKBOX=re.compile(r"^\s*[-*+]\s+\[[ xX]\]\s+")
REQ_ID=re.compile(r"\b[A-Z][A-Z0-9]{1,11}[-_](?:REQ[-_]?)?\d{2,6}\b")
CODE_EXT="c|h|cc|cpp|cxx|hpp|rs|py|reaper|js|jsx|ts|tsx|java|kt|go|cs|swift|m|mm|qml|slint|sh|ps1|bat|cmake"
CODE_PATH=re.compile(r"(?<![\w./-])((?:src|app|apps|core|runtime|lib|libs|include|kernel|drivers|services|modules|tests|test|tools)/[\w./@+-]+\.(?:"+CODE_EXT+r"))")
LINK=re.compile(r"!?[[][^]]*[]]\(([^)]+)\)")
FENCE=chr(96)*3

def category(path, body):
    p=path.lower().replace("\\","/"); name=p.rsplit("/",1)[-1]; parts=p.split("/")
    if any(x in parts for x in ("archive","archived","legacy","deprecated","recovered","backup","backups")): return "archive"
    if name.startswith("readme"): return "readme"
    if name.startswith(("license","licence","copying","notice")): return "legal"
    if name.startswith(("changelog","changes","history","release-notes","release_notes")): return "changelog"
    if name in {"contributing.md","security.md","code_of_conduct.md","support.md"}: return "repository-policy"
    if "roadmap" in p or name.endswith(("-plan.md","_plan.md")): return "roadmap"
    if any(x in p for x in ("design-system","/design/","visual","palette","typography","theme")): return "design-system"
    if any(x in p for x in ("architecture","contract","protocol","spec","requirement","acceptance","api-schema")): return "specification-candidate"
    if any(x in p for x in ("tutorial","how-to","how_to","guide","handbook","manual")): return "guide"
    n=sum(bool(NORMATIVE.search(x) or CHECKBOX.search(x)) for x in body.splitlines())
    if n>=3: return "specification"
    if n: return "mixed-reference-and-requirements"
    if FENCE in body or "~~~" in body: return "technical-reference"
    return "reference"

def extract_requirements(body):
    out=[]; fenced=False; marker=""
    for i,line in enumerate(body.splitlines(),1):
        s=line.lstrip()
        if s.startswith(FENCE) or s.startswith("~~~"):
            c=s[0]
            if not fenced: fenced=True; marker=c
            elif marker==c: fenced=False; marker=""
            continue
        if fenced: continue
        cb=bool(CHECKBOX.search(line))
        if NORMATIVE.search(line) or cb or REQ_ID.search(line):
            if line.strip(): out.append({"line":i,"ids":sorted(set(REQ_ID.findall(line))),"kind":"checklist" if cb else "normative","text":line.strip()[:600]})
    return out

def record(repo, root, path):
    raw=path.read_bytes(); body=raw.decode("utf-8-sig",errors="replace"); rel=path.relative_to(root).as_posix()
    links=[]
    for x in LINK.findall(body):
        x=x.strip().split("#",1)[0]
        if x and not x.startswith(("http://","https://","mailto:","data:")): links.append(x)
    req=extract_requirements(body)
    return {"repository":repo,"path":rel,"sha256":hashlib.sha256(raw).hexdigest(),
      "git_blob_sha":hashlib.sha1(f"blob {len(raw)}\0".encode()+raw).hexdigest(),
      "size_bytes":len(raw),"category":category(rel,body),
      "headings":[x.lstrip("#").strip()[:180] for x in body.splitlines() if x.lstrip().startswith("#")][:80],
      "requirements":req,"requirement_count":len(req),
      "code_references":sorted(set(CODE_PATH.findall(body))),"relative_links":sorted(set(links)),
      "implementation_status":"unverified","implementation_files":[],"test_files":[],"verification_evidence":[]}

def scan(root):
    docs=[]; counts={}
    for repo in sorted((x for x in root.iterdir() if x.is_dir() and x.name not in EXCLUDED),key=lambda x:x.name.casefold()):
        if not ((repo/".git").exists() or any((repo/y).exists() for y in ("README.md","pyproject.toml","Cargo.toml","CMakeLists.txt"))): continue
        files=[p for p in repo.rglob("*") if p.is_file() and p.suffix.lower() in SUFFIXES and not any(q in EXCLUDED for q in p.relative_to(repo).parts)]
        files.sort(key=lambda p:p.relative_to(repo).as_posix().casefold())
        counts[repo.name]=len(files); docs.extend(record(repo.name,repo,p) for p in files)
    dup=defaultdict(list)
    for d in docs: dup[d["sha256"]].append(d["repository"]+"/"+d["path"])
    groups={k:v for k,v in dup.items() if len(v)>1}
    for d in docs: d["duplicate_paths"]=groups.get(d["sha256"],[])
    cats=Counter(d["category"] for d in docs)
    summary={"repositories":len(counts),"markdown_files":len(docs),
      "documents_with_requirements":sum(bool(d["requirement_count"]) for d in docs),
      "extracted_requirement_lines":sum(d["requirement_count"] for d in docs),
      "documents_with_code_references":sum(bool(d["code_references"]) for d in docs),
      "duplicate_content_groups":len(groups),"verified_implementations":0,
      "unverified_documents":len(docs),"repository_counts":counts,"category_counts":dict(sorted(cats.items()))}
    return {"schema_version":1,"tool":"portfolio-markdown-implementation-audit","summary":summary,"documents":docs}

def self_test():
    assert category("README.md","")=="readme"
    assert category("LICENSE.md","")=="legal"
    assert len(extract_requirements("The loader MUST validate input.\n- [ ] Add test\nREQ-102: stable ABI"))==3
    assert CODE_PATH.findall("See src/core/loader.c and tests/test_loader.py")==["src/core/loader.c","tests/test_loader.py"]

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--portfolio-root",type=Path,required=True); p.add_argument("--output-dir",type=Path,required=True); p.add_argument("--self-test",action="store_true")
    a=p.parse_args()
    if a.self_test: self_test(); print("audit self-tests: PASS"); return
    report=scan(a.portfolio_root.resolve()); out=a.output_dir.resolve(); out.mkdir(parents=True,exist_ok=True); s=report["summary"]
    (out/"markdown-inventory.json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    fields=["repository","path","category","git_blob_sha","sha256","size_bytes","requirement_count","requirements","code_references","relative_links","implementation_status"]
    with (out/"markdown-implementation-queue.csv").open("w",encoding="utf-8-sig",newline="") as f:
        w=csv.DictWriter(f,fieldnames=fields); w.writeheader()
        for d in report["documents"]:
            row=dict(d); row["requirements"]=json.dumps(d["requirements"],ensure_ascii=False); row["code_references"]="; ".join(d["code_references"]); row["relative_links"]="; ".join(d["relative_links"]); w.writerow({k:row.get(k,"") for k in fields})
    lines=["# Portfolio Markdown Audit","",f"- Repositories: **{s['repositories']}**",f"- Markdown documents: **{s['markdown_files']}**",f"- Documents with requirements: **{s['documents_with_requirements']}**",f"- Extracted requirement lines: **{s['extracted_requirement_lines']}**",f"- Documents with source references: **{s['documents_with_code_references']}**",f"- Duplicate-content groups: **{s['duplicate_content_groups']}**","- Verified implementations: **0** (requires evidence)","","## Repository totals","","| Repository | Markdown files |","|---|---:|"]
    lines += [f"| {k} | {v} |" for k,v in sorted(s["repository_counts"].items())]
    lines += ["","## Categories","","| Category | Count |","|---|---:|"]
    lines += [f"| {k} | {v} |" for k,v in sorted(s["category_counts"].items())]
    lines += ["","All documents start as unverified. Requirements need source mappings and passing tests. README, legal, changelog, archive and reference documents are not mechanically converted into application code.",""]
    (out/"markdown-audit-summary.md").write_text("\n".join(lines),encoding="utf-8")
    print(json.dumps(s,ensure_ascii=False,indent=2))

if __name__=="__main__": main()
