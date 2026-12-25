#!/usr/bin/env python3
"""Check that every tracked HTML route has a Reaper scene descriptor.

This is a coverage gate, not a claim that CSS/JS behavior has already been
ported or that a native renderer is production-qualified.
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from html.parser import HTMLParser
from pathlib import Path, PurePosixPath

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "web-surfaces" / "manifest.rpr"
ROW_RE = re.compile(
    r'\[\s*"([^"]+\.html?)"\s*,\s*"([^"]+\.rpr)"\s*,\s*"([^"]+)"',
    re.IGNORECASE,
)
EXCLUDED_PARTS = {
    ".git", ".venv", "venv", "node_modules", "build", "dist",
    "coverage", "__pycache__", "vendor", "third_party",
}


class SurfaceAssets(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.css: set[str] = set()
        self.js: set[str] = set()
        self.inline_css = 0
        self.inline_js = 0

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        values = {key.lower(): value for key, value in attrs}
        if tag.lower() == "link":
            rel = (values.get("rel") or "").lower().split()
            href = values.get("href") or ""
            if "stylesheet" in rel and href:
                self.css.add(href)
        elif tag.lower() == "style":
            self.inline_css += 1
        elif tag.lower() == "script":
            src = values.get("src") or ""
            if src:
                self.js.add(src)
            else:
                self.inline_js += 1


def tracked_html() -> list[str]:
    try:
        completed = subprocess.run(
            ["git", "ls-files", "-z"],
            cwd=ROOT,
            check=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )
        paths = completed.stdout.decode("utf-8", errors="replace").split("\0")
    except (OSError, subprocess.CalledProcessError):
        paths = [
            item.relative_to(ROOT).as_posix()
            for item in ROOT.rglob("*")
            if item.is_file()
            and not any(part in EXCLUDED_PARTS for part in item.relative_to(ROOT).parts)
        ]
    return sorted(
        path for path in paths
        if path and path.lower().endswith((".html", ".htm"))
        and not any(part in EXCLUDED_PARTS for part in PurePosixPath(path).parts)
    )


def parse_manifest() -> list[dict[str, str]]:
    if not MANIFEST.is_file():
        raise ValueError(f"missing manifest: {MANIFEST.relative_to(ROOT)}")
    content = MANIFEST.read_text(encoding="utf-8")
    return [
        {"source": match.group(1), "scene": match.group(2), "scene_id": match.group(3)}
        for match in ROW_RE.finditer(content)
    ]


def asset_summary(html_paths: list[str]) -> dict[str, int]:
    css: set[str] = set()
    js: set[str] = set()
    inline_css = 0
    inline_js = 0
    for relative in html_paths:
        source = ROOT / relative
        try:
            parser = SurfaceAssets()
            parser.feed(source.read_text(encoding="utf-8", errors="replace"))
        except OSError:
            continue
        css.update(parser.css)
        js.update(parser.js)
        inline_css += parser.inline_css
        inline_js += parser.inline_js
    return {
        "linked_css_references": len(css),
        "linked_js_references": len(js),
        "inline_css_blocks": inline_css,
        "inline_js_blocks": inline_js,
    }


def audit() -> dict[str, object]:
    pages = tracked_html()
    entries = parse_manifest()
    sources = [entry["source"] for entry in entries]
    duplicate_sources = sorted({item for item in sources if sources.count(item) > 1})
    missing_routes = sorted(set(pages) - set(sources))
    stale_routes = sorted(set(sources) - set(pages))
    missing_scenes: list[str] = []
    unsafe_scenes: list[str] = []

    root_resolved = ROOT.resolve()
    for entry in entries:
        relative = PurePosixPath(entry["scene"])
        candidate = (ROOT / Path(*relative.parts)).resolve()
        if not candidate.is_relative_to(root_resolved):
            unsafe_scenes.append(entry["scene"])
        elif not candidate.is_file() or candidate.stat().st_size == 0:
            missing_scenes.append(entry["scene"])

    return {
        "repository": ROOT.name,
        "html_routes": len(pages),
        "manifest_routes": len(entries),
        "unique_scene_files": len({item["scene"] for item in entries}),
        "missing_routes": missing_routes,
        "stale_routes": stale_routes,
        "duplicate_sources": duplicate_sources,
        "missing_scenes": sorted(set(missing_scenes)),
        "unsafe_scenes": sorted(set(unsafe_scenes)),
        "assets": asset_summary(pages),
        "coverage_ok": not any(
            (missing_routes, stale_routes, duplicate_sources, missing_scenes, unsafe_scenes)
        ),
        "css_js_parity": "not_verified",
        "native_renderer_parity": "not_verified",
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json", action="store_true", help="print the audit as JSON")
    args = parser.parse_args()

    try:
        result = audit()
    except (OSError, ValueError) as error:
        print(f"ERROR: {error}", file=sys.stderr)
        return 2

    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        assets = result["assets"]
        print(f"Repository: {result['repository']}")
        print(f"Tracked HTML routes: {result['html_routes']}")
        print(f"Manifest routes: {result['manifest_routes']}")
        print(f"Unique Reaper scene files: {result['unique_scene_files']}")
        print(
            "Linked assets: "
            f"{assets['linked_css_references']} CSS / "
            f"{assets['linked_js_references']} JS references; "
            f"{assets['inline_css_blocks']} inline CSS blocks / "
            f"{assets['inline_js_blocks']} inline JS blocks"
        )
        for key, label in (
            ("missing_routes", "Unmapped HTML routes"),
            ("stale_routes", "Manifest routes without source"),
            ("duplicate_sources", "Duplicate manifest sources"),
            ("missing_scenes", "Missing Reaper scenes"),
            ("unsafe_scenes", "Unsafe scene paths"),
        ):
            values = result[key]
            print(f"{label}: {len(values)}")
            for value in values:
                print(f"  - {value}")
        print(f"Coverage gate: {'PASS' if result['coverage_ok'] else 'FAIL'}")
        print("CSS/JS behavior parity: NOT VERIFIED")
        print("Native host rendering parity: NOT VERIFIED")

    return 0 if result["coverage_ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
