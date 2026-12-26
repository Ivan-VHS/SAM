#!/usr/bin/env python3
"""Generate a read-only, evidence-based map of the current repository."""
import argparse
import datetime
import html
import json
import re
import sys
from pathlib import Path

GROUPS = {
    "Experience": {"apps", "applications", "app", "desktop", "desktop-native", "native_gui", "studio", "ui", "web", "web-surfaces", "site", "product-site", "mobile", "dashboard", "control-center", "mora", "portal", "workbench"},
    "Product domains": {"modules", "domains", "product-core", "projects", "project", "games", "animation", "compositing", "generation", "render", "pipeline", "timeline", "story", "media", "audio", "characters", "content", "research", "book", "catalogs", "training", "slices", "math", "models", "engines", "frameworks"},
    "Core & execution": {"src", "include", "core", "native", "kernel", "runtime", "backend", "language", "reaper", "crates", "foundation", "system", "boot", "services", "platform", "python", "csharp", "native-k3", "native-swift"},
    "Contracts & integrations": {"integrations", "integration", "federation", "ecosystem", "reaper_ecosystem", "adapters", "bindings", "contracts", "schemas", "interfaces", "connectors", "interop", "api", "apis"},
    "Verification & delivery": {"tests", "test", "conformance", "fixtures", "examples", "audit", "governance", "docs", "distribution", "packaging", "release", "scripts", "tools", "automation", "security", "quality", "spec", "formal", "assets", "artifacts", "evidence", "archive", "licenses"},
}
BUILD = {"CMakeLists.txt", "CMakePresets.json", "Cargo.toml", "pyproject.toml", "package.json", "Makefile", "go.mod", "Directory.Build.props", "pom.xml", "build.gradle", "meson.build"}
ENTRY = BUILD | {"README.md", "ARCHITECTURE.md", "CONTROL_CENTER.md", "main.rpr", "DIND.rpr", "dind_studio.rpr", "index.html", "mkdocs.yml"}
SKIP = {".git", ".venv", "venv", "node_modules", "__pycache__", "build", "dist", "target", "out", "coverage"}


def scan(root):
    root = root.resolve()
    readme = (root / "README.md").read_text(encoding="utf-8", errors="replace") if (root / "README.md").exists() else ""
    title = next((re.sub(r"^#\s+", "", x).strip() for x in readme.splitlines() if x.startswith("# ")), root.name)
    lines = [re.sub(r"<[^>]+>", " ", x).strip() for x in readme.splitlines()[1:30]]
    purpose = next((re.sub(r"\s+", " ", x).strip()[:220] for x in lines if len(x.strip()) > 24 and not x.strip().lower().startswith(("english", "русский", "українська", "简体中文"))), "Repository structure and engineering surfaces.")
    dirs = sorted((p for p in root.iterdir() if p.is_dir() and p.name not in SKIP and not p.name.startswith(".")), key=lambda p: p.name.lower())
    modules = {name: [] for name in GROUPS}
    for p in dirs:
        category = next((name for name, values in GROUPS.items() if p.name.lower() in values), "Product domains")
        if p.name.lower().startswith("native-") or p.name.lower().endswith("-native"): category = "Core & execution"
        if "test" in p.name.lower() or "audit" in p.name.lower(): category = "Verification & delivery"
        modules[category].append(p.name)
    architecture = []
    for folder in (".architecture", "contracts", "schemas"):
        base = root / folder
        if base.is_dir():
            architecture += [p.relative_to(root).as_posix() for p in sorted(base.iterdir()) if p.is_file() and p.suffix.lower() in {".json", ".yaml", ".yml", ".md"}]
            if folder in {"contracts", "schemas"}:
                for sub in sorted(base.iterdir()):
                    if sub.is_dir(): architecture += [p.relative_to(root).as_posix() for p in sorted(sub.iterdir()) if p.is_file() and p.suffix.lower() in {".json", ".yaml", ".yml", ".md"}]
    if not architecture: architecture = [p for p in ("ARCHITECTURE.md", "ECOSYSTEM_BOUNDARIES.md", "CONTROL_CENTER.md") if (root / p).exists()]
    workflows = []
    for folder in (root / ".github/workflows", root / ".forgejo/workflows"):
        if folder.is_dir(): workflows += [p.relative_to(root).as_posix() for p in sorted(folder.iterdir()) if p.is_file()]
    root_files = [p.name for p in root.iterdir() if p.is_file()]
    entry = [p for p in root_files if p in ENTRY or (p.endswith((".rpr", ".rprc")) and p.lower().startswith(("main", "dind")))][:24]
    build = [p for p in root_files if p in BUILD]
    tests = [p.name for p in dirs if p.name.lower() in {"tests", "test", "conformance", "fixtures", "spec", "specs"} or "test" in p.name.lower()]
    commands = []
    fence = re.escape(chr(96) * 3)
    for block in re.findall(fence + r"(?:sh|bash|shell|console)?\s*\n(.*?)" + fence + r"|~~~(?:sh|bash|shell|console)?\s*\n(.*?)~~~", readme, re.S | re.I):
        for raw in (block[0] or block[1]).splitlines():
            cmd = raw.strip().lstrip("$> ")
            if cmd.startswith(("cmake ", "ctest ", "make", "python ", "python3 ", "pytest", "cargo ", "npm ", "pnpm ", "dotnet ", "go ", "pip ", "uv ")): commands.append(cmd)
            if len(commands) >= 8: break
        if len(commands) >= 8: break
    return {"repo": root.name, "title": title, "purpose": purpose, "modules": modules, "count": len(dirs), "architecture": architecture[:180], "workflows": workflows, "entry": entry, "build": build, "tests": tests, "commands": commands}


def markdown(d, stamp):
    tick = chr(96)
    fence = tick * 3
    out = [f"# {d['title']} — Repository Atlas", "", f"> {d['purpose']}", "", f"_Generated {stamp} by {tick}tools/repository_atlas.py{tick}._", "", "## At a glance", "", "| Signal | Found |", "|---|---:|", f"| Module roots | {d['count']} |", f"| Architecture / contract files | {len(d['architecture'])} |", f"| CI workflows | {len(d['workflows'])} |", f"| Test roots | {len(d['tests'])} |", f"| Build manifests | {len(d['build'])} |", "", "## System reading path", "", fence + "mermaid", 'flowchart LR', '  A["Experience"] --> B["Product domains"] --> C["Core & execution"] --> D["Contracts & integrations"] --> E["Verification & delivery"]', fence, "", "This is a navigation path, not an inferred dependency graph. Architecture registries remain authoritative.", "", "## Module shelves", ""]
    for name, values in d["modules"].items():
        if values: out += [f"### {name}", "", ", ".join(f"{tick}{v}/{tick}" for v in values), ""]
    out += ["## Architecture & contracts", ""] + ([f"- [{p}]({p})" for p in d["architecture"]] or ["- No architecture registry detected; use the project documentation."])
    out += ["", "## Delivery", "", "Build manifests: " + (", ".join(f"{tick}{x}{tick}" for x in d["build"]) or "none detected") + ".", "", "Test roots: " + (", ".join(f"{tick}{x}/{tick}" for x in d["tests"]) or "none detected") + ".", "", f"Discovered {len(d['workflows'])} workflow files."]
    out += [f"- [{p}]({p})" for p in d["workflows"][:24]]
    out += ["", "## Entry points", ""] + ([f"- [{p}]({p})" for p in d["entry"]] or ["- Start with README.md."])
    if d["commands"]: out += ["", "## Commands copied from README", "", fence + "sh"] + d["commands"] + [fence]
    out += ["", "## Integrity rules", "", "- A directory is an inventory signal, not proof of runtime integration.", "- Existing architecture manifests and contracts remain the source of truth.", "- The generator only writes Atlas reports; it does not alter project modules.", ""]
    return "\n".join(out)


def page(d, stamp):
    esc = lambda x: html.escape(str(x), quote=True)
    cards = []
    for group, values in d["modules"].items():
        for name in values: cards.append(f'<article class="card"><small>{esc(group)}</small><h3>{esc(name)}/</h3><p>Discovered top-level module root.</p></article>')
    def rows(paths, kind): return "".join(f'<a class="file" href="{esc(p)}"><b>{kind}</b><span>{esc(p)}</span><i>↗</i></a>' for p in paths) or '<p class="muted">No entries discovered.</p>'
    chips = lambda xs: "".join(f'<span class="chip">{esc(x)}</span>' for x in xs) or '<span class="muted">None detected.</span>'
    commands = "".join(f'<li><code>{esc(x)}</code></li>' for x in d["commands"]) or '<li class="muted">No commands extracted from README.</li>'
    return f'''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="color-scheme" content="dark"><title>{esc(d['title'])} — Repository Atlas</title><style>
:root{{--bg:#090a0c;--panel:#14171c;--line:#2a3039;--ink:#f4f5f6;--muted:#9ba5b1;--accent:#f0d12d}}*{{box-sizing:border-box}}body{{margin:0;background:radial-gradient(ellipse at 85% 0,#574a172b,transparent 38%),var(--bg);color:var(--ink);font:15px/1.55 system-ui,sans-serif}}main{{max-width:1200px;margin:auto;padding:32px 22px 60px}}.brand,small{{color:var(--accent);font-size:11px;letter-spacing:.15em;text-transform:uppercase}}h1{{font-size:clamp(38px,6vw,66px);letter-spacing:-.05em;line-height:1.05;margin:16px 0}}.purpose{{max-width:780px;color:#c3c9d0;font-size:17px}}.muted,.stamp{{color:var(--muted);font-size:12px}}.stats{{display:grid;grid-template-columns:repeat(5,1fr);gap:10px;margin:30px 0}}.stat,.panel,.card{{background:var(--panel);border:1px solid var(--line);border-radius:15px}}.stat{{padding:16px}}.stat strong{{display:block;color:var(--ink);font-size:29px;letter-spacing:0}}.stat span{{color:var(--muted);font-size:11px}}.bar{{display:flex;justify-content:space-between;gap:12px;align-items:center;border-bottom:1px solid var(--line);padding:10px 0 16px;margin:30px 0 20px}}button,input{{border:1px solid var(--line);border-radius:99px;padding:9px 13px;background:var(--panel);color:var(--ink);cursor:pointer}}button.active{{color:var(--accent);border-color:#f0d12d66}}input{{min-width:230px}}.view{{display:none}}.view.active{{display:block}}h2{{font-size:22px}}.grid{{display:grid;grid-template-columns:repeat(3,1fr);gap:10px}}.card{{padding:18px;min-height:130px}}.card h3{{margin:14px 0 3px;font-size:18px}}.card p{{color:var(--muted);font-size:12px}}.cols{{display:grid;grid-template-columns:1fr 1fr;gap:12px}}.panel{{padding:19px;margin-bottom:12px}}.files{{display:grid;gap:7px}}.file{{display:flex;gap:10px;align-items:center;padding:9px;background:#1b1f25;border-radius:9px;font-size:12px;overflow-wrap:anywhere}}.file b,.file i{{color:var(--accent);font-size:10px;font-style:normal}}.file span{{flex:1}}.chips{{display:flex;gap:7px;flex-wrap:wrap}}.chip{{font-size:11px;padding:6px 10px;border:1px solid var(--line);border-radius:99px}}.path{{display:grid;grid-template-columns:repeat(5,1fr);gap:8px}}.step{{background:var(--panel);border:1px solid var(--line);border-radius:12px;padding:14px}}.step strong{{display:block;margin-top:8px;font-size:13px}}.note{{margin-top:15px;padding:13px 15px;border-left:2px solid var(--accent);background:#f0d12d12;color:#dad4bb;font-size:12px}}footer{{border-top:1px solid var(--line);margin-top:38px;padding-top:15px;color:var(--muted);font-size:10px;letter-spacing:.14em}}[hidden]{{display:none!important}}@media(max-width:780px){{.stats{{grid-template-columns:repeat(3,1fr)}}.grid{{grid-template-columns:repeat(2,1fr)}}.cols{{grid-template-columns:1fr}}.path{{grid-template-columns:repeat(2,1fr)}}}}@media(max-width:520px){{main{{padding:20px 14px}}.stats{{grid-template-columns:repeat(2,1fr)}}.grid,.path{{grid-template-columns:1fr}}.bar{{align-items:stretch;flex-direction:column}}input{{width:100%}}}}
</style><main><div class="brand">◼ Repository Atlas / Evidence-first map</div><h1>{esc(d['title'])}</h1><p class="purpose">{esc(d['purpose'])}</p><p class="stamp">{esc(d['repo'])} · generated {esc(stamp)}</p><section class="stats"><div class="stat"><strong>{d['count']}</strong><span>Module roots</span></div><div class="stat"><strong>{len(d['architecture'])}</strong><span>Architecture files</span></div><div class="stat"><strong>{len(d['workflows'])}</strong><span>CI workflows</span></div><div class="stat"><strong>{len(d['tests'])}</strong><span>Test roots</span></div><div class="stat"><strong>{len(d['build'])}</strong><span>Build manifests</span></div></section>
<div class="bar"><nav><button class="active" data-tab="overview">Overview</button> <button data-tab="modules">Modules</button> <button data-tab="architecture">Architecture</button> <button data-tab="delivery">Delivery</button></nav><input id="search" placeholder="Search module roots…"></div>
<section class="view active" id="overview"><h2>One product, five connected shelves</h2><div class="path"><div class="step"><small>01 / EXPERIENCE</small><strong>Experience</strong></div><div class="step"><small>02 / PRODUCT</small><strong>Product domains</strong></div><div class="step"><small>03 / CORE</small><strong>Core & execution</strong></div><div class="step"><small>04 / BINDING</small><strong>Contracts & integrations</strong></div><div class="step"><small>05 / EVIDENCE</small><strong>Verification & delivery</strong></div></div><div class="cols" style="margin-top:12px"><div class="panel"><h3>Entry points</h3><div class="files">{rows(d['entry'],'DOC')}</div></div><div class="panel"><h3>Build manifests</h3><div class="chips">{chips(d['build'])}</div><h3>Test roots</h3><div class="chips">{chips(d['tests'])}</div></div></div><div class="note">A directory is an inventory signal, not proof of executable integration. Follow architecture registries, contracts and tests before treating a module as wired into the product.</div></section>
<section class="view" id="modules"><h2>Module map</h2><p class="muted">Top-level directories grouped by their likely role.</p><div class="grid" id="grid">{''.join(cards) or '<p class="muted">No module roots found.</p>'}</div></section>
<section class="view" id="architecture"><h2>Architecture & contracts</h2><div class="panel"><div class="files">{rows(d['architecture'],'MAP')}</div></div><div class="note">Existing manifests remain authoritative. Atlas is a generated navigation layer, not a competing source of truth.</div></section>
<section class="view" id="delivery"><h2>Build, test & delivery</h2><div class="cols"><div class="panel"><h3>Workflow inventory · {len(d['workflows'])}</h3><div class="files">{rows(d['workflows'][:30],'CI')}</div><p class="muted">{max(0,len(d['workflows'])-30)} more workflows not expanded here.</p></div><div class="panel"><h3>Commands copied from README</h3><ol>{commands}</ol><p class="muted">Build instructions are never inferred.</p></div></div></section><footer>REPOSITORY ATLAS · READ-ONLY SCAN · NO SOURCE MODULES ALTERED</footer></main>
<script>const tabs=[...document.querySelectorAll('[data-tab]')],views=[...document.querySelectorAll('.view')];tabs.forEach(b=>b.addEventListener('click',()=>{{tabs.forEach(x=>x.classList.toggle('active',x===b));views.forEach(v=>v.classList.toggle('active',v.id===b.dataset.tab));}}));document.getElementById('search').addEventListener('input',e=>{{const q=e.target.value.toLowerCase();document.querySelectorAll('.card').forEach(c=>c.hidden=!c.textContent.toLowerCase().includes(q));}});</script></html>'''


def main():
    parser = argparse.ArgumentParser(description="Generate the visual and Markdown repository atlas.")
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--output-dir", type=Path)
    parser.add_argument("--check", action="store_true", help="validate discovered architecture JSON")
    args = parser.parse_args()
    root = args.root.resolve()
    if not root.is_dir(): print("Repository root not found", file=sys.stderr); return 2
    data = scan(root)
    if args.check:
        invalid = []
        for rel in data["architecture"]:
            if rel.endswith(".json"):
                try: json.loads((root / rel).read_text(encoding="utf-8"))
                except (OSError, json.JSONDecodeError) as exc: invalid.append(f"{rel}: {exc}")
        if invalid: print("Atlas check failed:\n" + "\n".join(invalid)); return 1
        print(f"Atlas check passed: {data['count']} module roots, {len(data['architecture'])} architecture files, {len(data['workflows'])} workflows."); return 0
    stamp = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    out = (args.output_dir or root).resolve(); out.mkdir(parents=True, exist_ok=True)
    (out / "ATLAS.html").write_text(page(data, stamp), encoding="utf-8")
    (out / "ATLAS.md").write_text(markdown(data, stamp), encoding="utf-8")
    print(f"Generated {out / 'ATLAS.html'} and {out / 'ATLAS.md'} for {data['repo']}."); return 0

if __name__ == "__main__": raise SystemExit(main())
