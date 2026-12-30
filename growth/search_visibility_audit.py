#!/usr/bin/env python3
"""Offline HTML search-visibility audit using only the Python standard library."""
from __future__ import annotations
import argparse
from html.parser import HTMLParser
from pathlib import Path
import os
import sys

SKIP_DIRS = {".git", ".venv", "node_modules", "build", "dist", "vendor"}

class PageParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.title = ""
        self.lang = ""
        self.description = ""
        self.robots = ""
        self.og_title = ""
        self.og_description = ""
        self.canonical_count = 0
        self.h1_count = 0
        self.images_without_alt = []
        self.in_title = False
        self.image_number = 0

    def handle_starttag(self, tag, attrs):
        values = {key.lower(): value or "" for key, value in attrs}
        tag = tag.lower()
        if tag == "html":
            self.lang = values.get("lang", "").strip()
        elif tag == "title":
            self.in_title = True
        elif tag == "h1":
            self.h1_count += 1
        elif tag == "img":
            self.image_number += 1
            if "alt" not in values:
                self.images_without_alt.append(f"image #{self.image_number}")
        elif tag == "meta":
            key = (values.get("name") or values.get("property") or "").lower()
            content = values.get("content", "").strip()
            if key == "description":
                self.description = content
            elif key == "robots":
                self.robots = content.lower()
            elif key == "og:title":
                self.og_title = content
            elif key == "og:description":
                self.og_description = content
        elif tag == "link" and "canonical" in values.get("rel", "").lower().split():
            self.canonical_count += 1

    def handle_endtag(self, tag):
        if tag.lower() == "title":
            self.in_title = False

    def handle_data(self, data):
        if self.in_title:
            self.title += data.strip()

def audit(path, require_canonical):
    parser = PageParser()
    try:
        parser.feed(path.read_text(encoding="utf-8", errors="replace"))
        parser.close()
    except Exception as exc:
        return [f"{path}: unable to parse HTML: {exc}"]
    issues = []
    label = str(path)
    if not parser.lang:
        issues.append(f"{label}: missing <html lang>")
    if not parser.title:
        issues.append(f"{label}: missing <title>")
    noindex = "noindex" in parser.robots
    if not noindex:
        if not parser.description:
            issues.append(f"{label}: missing meta description")
        if not parser.og_title:
            issues.append(f"{label}: missing og:title")
        if not parser.og_description:
            issues.append(f"{label}: missing og:description")
        if parser.h1_count == 0:
            issues.append(f"{label}: missing primary <h1>")
        if require_canonical and parser.canonical_count != 1:
            issues.append(f"{label}: expected exactly one canonical link when PUBLIC_SITE_URL is configured")
    for image in parser.images_without_alt:
        issues.append(f"{label}: {image} is missing an alt attribute")
    if parser.canonical_count > 1:
        issues.append(f"{label}: multiple canonical links")
    return issues

def discover(root, requested):
    if requested:
        candidates = [Path(item) if Path(item).is_absolute() else root / item for item in requested]
    else:
        candidates = [root / name for name in ("site", "product-site") if (root / name).exists()]
    files = []
    for candidate in candidates:
        if candidate.is_file() and candidate.suffix.lower() in {".html", ".htm"}:
            files.append(candidate)
        elif candidate.is_dir():
            for path in candidate.rglob("*"):
                if any(part in SKIP_DIRS for part in path.parts):
                    continue
                if path.is_file() and path.suffix.lower() in {".html", ".htm"}:
                    files.append(path)
    return sorted(set(files))

def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("paths", nargs="*", help="HTML files or directories; defaults to site/ and product-site/")
    cli.add_argument("--strict", action="store_true", help="return exit code 1 when any issue is found")
    args = cli.parse_args()
    files = discover(Path.cwd(), args.paths)
    if not files:
        print("No public site/ or product-site/ HTML files found; website audit skipped.")
        return 0
    issues = []
    require_canonical = bool(os.environ.get("PUBLIC_SITE_URL", "").strip())
    for path in files:
        issues.extend(audit(path, require_canonical))
    print(f"Audited {len(files)} HTML page(s).")
    if issues:
        for issue in issues:
            print(f"WARNING: {issue}")
        print(f"Found {len(issues)} issue(s).")
        return 1 if args.strict else 0
    print("Search-visibility checks passed.")
    return 0

if __name__ == "__main__":
    sys.exit(main())
