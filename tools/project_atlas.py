#!/usr/bin/env python3
"""Build and validate a self-contained Project Atlas using only Python's standard library."""

from __future__ import annotations

import argparse
import html
import json
import re
import sys
from pathlib import Path
from urllib.parse import quote

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "project-atlas" / "atlas.json"
OUTPUT = ROOT / "PROJECT_ATLAS.html"
SCHEMA = "project-atlas.v1"


def load_manifest() -> dict:
    try:
        data = json.loads(MANIFEST.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise ValueError("project-atlas/atlas.json is missing") from exc
    except json.JSONDecodeError as exc:
        raise ValueError(f"Invalid atlas JSON: {exc}") from exc

    if data.get("schema") != SCHEMA or data.get("version") != 1:
        raise ValueError(f"Expected {SCHEMA} version 1")
    required = ("repository", "summary", "flow", "modules", "sources", "verification", "boundaries", "ecosystem")
    for key in required:
        if key not in data:
            raise ValueError(f"Missing manifest field: {key}")

    repo = data["repository"]
    if not re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", str(repo.get("full_name", ""))):
        raise ValueError("repository.full_name must use owner/name form")
    if not repo.get("name") or not repo.get("subtitle") or not data.get("summary"):
        raise ValueError("repository.name, subtitle and summary are required")

    ids = [item.get("id") for item in data["modules"]]
    if not ids or any(not item for item in ids) or len(ids) != len(set(ids)):
        raise ValueError("modules must have unique non-empty ids")

    for section in ("flow", "modules", "sources", "verification", "boundaries", "ecosystem"):
        if not isinstance(data[section], list):
            raise ValueError(f"{section} must be an array")

    for section in ("modules", "sources"):
        for item in data[section]:
            path = item.get("path")
            if not path:
                raise ValueError(f"Every {section} entry needs a path")
            candidate = Path(path)
            if candidate.is_absolute() or ".." in candidate.parts:
                raise ValueError(f"Unsafe repository path: {path}")
            resolved = (ROOT / candidate).resolve()
            if ROOT.resolve() not in resolved.parents and resolved != ROOT.resolve():
                raise ValueError(f"Path escapes repository root: {path}")
            if not resolved.exists():
                raise ValueError(f"Referenced path does not exist: {path}")

    for item in data["verification"]:
        if not item.get("label") or not item.get("command"):
            raise ValueError("Every verification entry needs label and command")
    for item in data["ecosystem"]:
        if not item.get("name") or not re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", str(item.get("full_name", ""))):
            raise ValueError("Every ecosystem edge needs name and owner/repository")
    return data


def esc(value: object) -> str:
    return html.escape(str(value), quote=True)


def gh_url(full_name: str, path: str) -> str:
    return f"https://github.com/{full_name}/blob/main/{quote(path, safe='/@._-')}"


def render(data: dict) -> str:
    repo = data["repository"]
    full_name = repo["full_name"]

    flow = "".join(
        f'<li><span class="num">{i:02d}</span><strong>{esc(x["label"])}</strong><p>{esc(x["detail"])}</p></li>'
        for i, x in enumerate(data["flow"], 1)
    )
    modules = "".join(
        f'<article class="card module" data-search="{esc(x["title"]+" "+x["layer"]+" "+x["description"])}">'
        f'<small>{esc(x["layer"])} <span>/{i:02d}</span></small><h3>{esc(x["title"])}</h3>'
        f'<p>{esc(x["description"])}</p><a href="{esc(gh_url(full_name,x["path"]))}">Source reference ↗</a></article>'
        for i, x in enumerate(data["modules"], 1)
    )
    sources = "".join(
        f'<a class="source" data-search="{esc(x["label"]+" "+x.get("note","")+" "+x["path"])}" href="{esc(gh_url(full_name,x["path"]))}" target="_blank" rel="noreferrer">'
        f'<span class="kind">{esc(x.get("kind","source"))}</span><span><b>{esc(x["label"])}</b><small>{esc(x.get("note",x["path"]))}</small></span><i>↗</i></a>'
        for x in data["sources"]
    )
    checks = "".join(
        f'<article class="command" data-search="{esc(x["label"]+" "+x["command"]+" "+x.get("scope",""))}">'
        f'<div><b>{esc(x["label"])}</b><button type="button" data-copy="{esc(x["command"])}">Copy</button></div>'
        f'<code>{esc(x["command"])}</code><p>{esc(x.get("scope",""))}</p></article>'
        for x in data["verification"]
    )
    boundaries = "".join(
        f'<article class="boundary"><span>!</span><div><b>{esc(x["title"])}</b><p>{esc(x["detail"])}</p></div></article>'
        for x in data["boundaries"]
    )
    edges = "".join(
        f'<a class="edge" data-search="{esc(x["name"]+" "+x["role"])}" href="https://github.com/{esc(x["full_name"])}" target="_blank" rel="noreferrer">'
        f'<b>{esc(x["name"])}</b><span>{esc(x["role"])}</span><i>↗</i></a>'
        for x in data["ecosystem"]
    )
    return f"""<!doctype html>
<html lang="en"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="color-scheme" content="dark"><meta name="description" content="{esc(data["summary"])}">
<title>{esc(repo["name"])} · Project Atlas</title>
<style>
:root{{--bg:#0b0d0e;--panel:#151a1a;--panel2:#1c2221;--line:#303838;--text:#f0f2ed;--muted:#aab2ac;--signal:#e6cf48;--radius:16px}}
*{{box-sizing:border-box}}html{{scroll-behavior:smooth}}body{{margin:0;background:radial-gradient(ellipse at 80% 0%,#272a1d 0,transparent 34rem),var(--bg);color:var(--text);font:15px/1.55 Inter,system-ui,-apple-system,"Segoe UI",sans-serif}}
a{{color:inherit;text-decoration:none}}a:hover{{color:var(--signal)}}.wrap{{width:min(1160px,calc(100% - 40px));margin:auto}}
header{{height:66px;border-bottom:1px solid var(--line);display:flex;align-items:center;justify-content:space-between}}
.brand{{font-size:12px;font-weight:800;letter-spacing:.17em;text-transform:uppercase;display:flex;gap:11px;align-items:center}}
.mark{{width:26px;height:26px;border:1px solid var(--signal);border-radius:7px;color:var(--signal);display:grid;place-items:center}}
.muted,.note{{color:var(--muted)}}.top{{font-size:11px;letter-spacing:.1em;text-transform:uppercase}}
.hero{{padding:72px 0 52px;display:grid;grid-template-columns:1.3fr .7fr;gap:40px;align-items:end}}
.kicker,.num,.kind{{color:var(--signal);text-transform:uppercase;letter-spacing:.15em;font-size:10px;font-weight:800}}
h1{{font-size:clamp(42px,7vw,80px);line-height:.96;letter-spacing:-.065em;margin:16px 0 18px}}h1 em{{font-style:normal;color:var(--signal)}}
.subtitle{{font-size:18px;color:#d7ddd6;margin:0}}.summary{{border-left:1px solid var(--line);padding:7px 0 7px 22px;color:var(--muted);font-size:14px}}
.path{{font:12px ui-monospace,monospace;color:var(--signal);margin-bottom:12px;overflow-wrap:anywhere}}
.stats{{display:flex;gap:8px;flex-wrap:wrap;margin-top:25px}}.stat{{border:1px solid var(--line);background:var(--panel);border-radius:99px;padding:6px 10px;color:var(--muted);font-size:11px}}.stat b{{color:var(--text);margin-right:5px}}
.toolbar{{border-block:1px solid var(--line);padding:13px 0;display:flex;align-items:center;justify-content:space-between;gap:14px}}
.toolbar label{{font-size:11px;color:var(--muted);letter-spacing:.14em;text-transform:uppercase}}input{{width:min(370px,100%);padding:10px 13px;background:#101414;border:1px solid var(--line);border-radius:9px;color:var(--text);font:inherit}}input:focus{{outline:1px solid var(--signal)}}
section{{padding:38px 0 46px}}.head{{display:flex;justify-content:space-between;align-items:end;gap:22px;margin-bottom:20px}}
.head h2{{font-size:clamp(24px,3vw,35px);letter-spacing:-.045em;margin:5px 0 0}}.head p{{font-size:12px;color:var(--muted);max-width:390px;margin:0}}
.flow{{list-style:none;padding:0;display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:10px}}
.flow li{{background:var(--panel);border:1px solid var(--line);border-radius:13px;padding:15px;min-height:135px}}.flow .num{{display:block;margin-bottom:16px;font:11px ui-monospace,monospace;color:var(--signal)}}.flow strong{{font-size:14px}}p{{margin:7px 0 0}}.flow p,.card p,.command p,.boundary p{{font-size:12px;color:var(--muted)}}
.grid{{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:12px}}.card{{padding:18px;background:linear-gradient(150deg,#1b2221,#111616);border:1px solid var(--line);border-radius:var(--radius);min-height:190px}}
.card small{{color:var(--signal);font-size:10px;letter-spacing:.1em;text-transform:uppercase}}.card small span{{float:right;color:var(--muted)}}.card h3{{font-size:18px;letter-spacing:-.03em;margin:18px 0 3px}}.card a{{display:inline-block;color:var(--signal);font-size:11px;font-weight:700;margin-top:15px}}
.list{{border-top:1px solid var(--line)}}.source,.edge{{display:grid;grid-template-columns:110px 1fr 20px;gap:15px;align-items:center;padding:15px 3px;border-bottom:1px solid var(--line)}}
.source small{{display:block;color:var(--muted);font-size:12px;margin-top:3px}}.source b,.edge b{{font-size:13px}}.source i,.edge i{{font-style:normal;color:var(--signal);text-align:right}}.kind{{font:10px ui-monospace,monospace}}
.commands{{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:11px}}.command{{padding:16px;border:1px solid var(--line);background:var(--panel);border-radius:13px}}
.command>div{{display:flex;justify-content:space-between;align-items:center;gap:10px;margin-bottom:12px}}.command b{{font-size:13px}}
button{{border:1px solid #414b45;background:#242b28;color:var(--text);padding:5px 9px;border-radius:7px;font-size:11px;cursor:pointer}}button:hover{{border-color:var(--signal);color:var(--signal)}}
.command code{{display:block;background:#080b0b;border:1px solid #27302d;border-radius:8px;padding:11px;color:#f3e8a4;font:12px/1.6 ui-monospace,monospace;overflow-wrap:anywhere}}
.boundaries{{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:10px}}.boundary{{display:flex;gap:12px;border:1px solid var(--line);background:var(--panel);border-radius:12px;padding:15px}}.boundary>span{{width:21px;height:21px;flex:0 0 21px;display:grid;place-items:center;border:1px solid var(--signal);border-radius:50%;color:var(--signal);font:12px ui-monospace,monospace}}.boundary b{{font-size:13px}}
.edge{{grid-template-columns:130px 1fr 20px}}.edge span{{font-size:12px;color:var(--muted)}}.empty{{display:none;color:var(--muted);font-size:12px;padding:14px 0}}
footer{{border-top:1px solid var(--line);padding:23px 0 35px;color:var(--muted);font-size:11px;display:flex;justify-content:space-between;gap:12px;flex-wrap:wrap}}footer code{{color:var(--signal)}}
@media(max-width:820px){{.hero{{grid-template-columns:1fr;gap:22px;padding-top:52px}}.summary{{border:0;border-top:1px solid var(--line);padding:16px 0 0}}.grid{{grid-template-columns:repeat(2,minmax(0,1fr))}}}}
@media(max-width:580px){{.wrap{{width:calc(100% - 26px)}}.top{{display:none}}.toolbar,.head{{align-items:flex-start;flex-direction:column}}input{{width:100%}}.grid,.commands,.boundaries{{grid-template-columns:1fr}}.source{{grid-template-columns:72px 1fr 16px;gap:8px}}.edge{{grid-template-columns:82px 1fr 16px;gap:8px}}}}
@media(prefers-reduced-motion:reduce){{html{{scroll-behavior:auto}}}}
</style></head>
<body>
<header class="wrap"><a class="brand" href="https://github.com/{esc(full_name)}"><span class="mark">A</span>Project Atlas</a><span class="top muted">Repository system map / v1.0</span></header>
<main class="wrap">
<section class="hero"><div><div class="kicker">A connected view of the whole project</div><h1>{esc(repo["name"])}<em>.</em><br>One system. One map.</h1><p class="subtitle">{esc(repo["subtitle"])}</p>
<div class="stats"><span class="stat"><b>{len(data["modules"]):02d}</b> modules</span><span class="stat"><b>{len(data["sources"]):02d}</b> sources</span><span class="stat"><b>{len(data["verification"]):02d}</b> checks</span><span class="stat"><b>{len(data["ecosystem"]):02d}</b> ecosystem links</span></div></div>
<aside class="summary"><div class="path">{esc(full_name)}</div>{esc(data["summary"])}</aside></section>
<div class="toolbar"><label for="search">Explore this map</label><input id="search" type="search" placeholder="Filter modules, sources, commands…"></div>
<section><div class="head"><div><div class="kicker">01 / FLOW</div><h2>How the system moves</h2></div><p>One readable path from input to useful output, with a clear responsibility at each stage.</p></div><ol class="flow">{flow}</ol></section>
<section><div class="head"><div><div class="kicker">02 / ARCHITECTURE</div><h2>Subsystems in one frame</h2></div><p>The major product surfaces, mapped to their source ownership.</p></div><div class="grid">{modules}</div><p class="empty" data-empty="modules">No matching modules.</p></section>
<section><div class="head"><div><div class="kicker">03 / SOURCE OF TRUTH</div><h2>Documents and contracts</h2></div><p>Links lead to tracked sources. The atlas indexes project knowledge rather than duplicating it.</p></div><div class="list">{sources}</div><p class="empty" data-empty="sources">No matching sources.</p></section>
<section><div class="head"><div><div class="kicker">04 / VERIFICATION</div><h2>Build. Check. Repeat.</h2></div><p>These are documented entry-point commands, not claims that tests have passed in this environment.</p></div><div class="commands">{checks}</div><p class="empty" data-empty="verification">No matching commands.</p></section>
<section><div class="head"><div><div class="kicker">05 / BOUNDARIES</div><h2>What the project does — and does not claim</h2></div><p>Explicit limits keep architecture, safety and release language honest.</p></div><div class="boundaries">{boundaries}</div></section>
<section><div class="head"><div><div class="kicker">06 / ECOSYSTEM</div><h2>Connections without ownership blur</h2></div><p>Related repositories are linked by responsibility, not accidental source coupling.</p></div><div class="list">{edges}</div><p class="empty" data-empty="ecosystem">No matching ecosystem links.</p></section>
</main>
<footer class="wrap"><span>Generated from <code>project-atlas/atlas.json</code> · {SCHEMA}</span><span>Rebuild: <code>python tools/project_atlas.py build</code></span><span><a href="https://github.com/{esc(full_name)}">Open repository ↗</a></span></footer>
<script>
(() => {{
 const input=document.getElementById("search");
 const groups=[["modules",".module"],["sources",".source"],["verification",".command"],["ecosystem",".edge"]];
 input.addEventListener("input",() => {{
  const term=input.value.trim().toLowerCase();
  for (const pair of groups) {{
   const cards=Array.from(document.querySelectorAll(pair[1])); let visible=0;
   for (const card of cards) {{ const match=!term||(card.dataset.search||card.textContent).toLowerCase().includes(term); card.hidden=!match; if(match) visible++; }}
   const empty=document.querySelector('[data-empty="'+pair[0]+'"]'); if(empty) empty.style.display=visible?"none":"block";
  }}
 }});
 document.querySelectorAll("[data-copy]").forEach(button => button.addEventListener("click",async () => {{
  try {{ await navigator.clipboard.writeText(button.dataset.copy||""); button.textContent="Copied"; }}
  catch (_) {{ button.textContent="Copy unavailable"; }}
 }}));
}})();
</script>
</body></html>
"""


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate or build the repository's self-contained Project Atlas.")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("validate", help="Validate the manifest and referenced repository paths.")
    commands.add_parser("build", help="Generate PROJECT_ATLAS.html.")
    commands.add_parser("check", help="Verify the committed HTML matches the manifest.")
    args = parser.parse_args()
    try:
        data = load_manifest()
        expected = render(data)
        if args.command == "validate":
            print(f"Atlas valid: {data['repository']['full_name']} ({len(data['modules'])} modules, {len(data['sources'])} sources)")
            return 0
        if args.command == "build":
            OUTPUT.write_text(expected, encoding="utf-8", newline="\n")
            print(f"Built {OUTPUT.relative_to(ROOT)}")
            return 0
        if not OUTPUT.exists():
            print("Atlas HTML is missing. Run: python tools/project_atlas.py build", file=sys.stderr)
            return 1
        actual = OUTPUT.read_text(encoding="utf-8")
        required = [data["repository"]["name"], data["repository"]["full_name"], data["repository"]["subtitle"], data["summary"]]
        for item in data["flow"]:
            required.extend((item["label"], item["detail"]))
        for item in data["modules"]:
            required.extend((item["title"], item["layer"], item["description"], item["path"]))
        for item in data["sources"]:
            required.extend((item["label"], item.get("kind", "source"), item.get("note", item["path"]), item["path"]))
        for item in data["verification"]:
            required.extend((item["label"], item["command"], item.get("scope", "")))
        for item in data["boundaries"]:
            required.extend((item["title"], item["detail"]))
        for item in data["ecosystem"]:
            required.extend((item["name"], item["full_name"], item["role"]))
        missing = [value for value in required if value and esc(value) not in actual]
        if missing:
            print("Atlas HTML is missing manifest content: " + ", ".join(missing[:6]), file=sys.stderr)
            return 1
        print(f"Atlas manifest and visible HTML content are consistent: {OUTPUT.relative_to(ROOT)}")
        return 0
    except (OSError, ValueError) as exc:
        print(f"Project Atlas error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
