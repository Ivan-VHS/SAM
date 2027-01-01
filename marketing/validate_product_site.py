#!/usr/bin/env python3
"""Validate static product-site HTML using only the Python standard library."""
from __future__ import annotations

import json
import sys
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit


class _PageParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.title_count = 0
        self.title_parts: list[str] = []
        self.h1_parts: list[list[str]] = []
        self.meta_descriptions: list[str] = []
        self.json_ld_parts: list[list[str]] = []
        self.ids: set[str] = set()
        self.duplicate_ids: set[str] = set()
        self.links: list[str] = []
        self.images: list[tuple[str, str | None]] = []
        self.external_scripts: list[str] = []
        self.external_styles: list[str] = []
        self._in_title = False
        self._in_h1 = False
        self._in_json_ld = False

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        values = dict(attrs)
        element_id = values.get("id")
        if element_id:
            if element_id in self.ids:
                self.duplicate_ids.add(element_id)
            self.ids.add(element_id)

        if tag == "title":
            self.title_count += 1
            self._in_title = True
        elif tag == "h1":
            self.h1_parts.append([])
            self._in_h1 = True
        elif tag == "meta" and (values.get("name") or "").lower() == "description":
            self.meta_descriptions.append((values.get("content") or "").strip())
        elif tag == "script" and (values.get("type") or "").lower() == "application/ld+json":
            self.json_ld_parts.append([])
            self._in_json_ld = True
        elif tag == "script" and values.get("src", "").startswith(("http://", "https://")):
            self.external_scripts.append(values["src"])
        elif tag == "link" and "stylesheet" in (values.get("rel") or "").lower().split():
            href = values.get("href") or ""
            if href.startswith(("http://", "https://")):
                self.external_styles.append(href)
            elif href:
                self.links.append(href)
        elif tag == "a":
            href = values.get("href")
            if href:
                self.links.append(href)
        elif tag == "img":
            self.images.append((values.get("src") or "", values.get("alt")))

    def handle_endtag(self, tag: str) -> None:
        if tag == "title":
            self._in_title = False
        elif tag == "h1":
            self._in_h1 = False
        elif tag == "script":
            self._in_json_ld = False

    def handle_data(self, data: str) -> None:
        if self._in_title:
            self.title_parts.append(data)
        if self._in_h1 and self.h1_parts:
            self.h1_parts[-1].append(data)
        if self._in_json_ld and self.json_ld_parts:
            self.json_ld_parts[-1].append(data)


def validate_html(html: str, page_path: Path, site_root: Path) -> list[str]:
    errors: list[str] = []
    parser = _PageParser()
    try:
        parser.feed(html)
        parser.close()
    except Exception as exc:
        return [f"HTML parsing failed: {exc}"]

    title = " ".join(parser.title_parts).strip()
    if parser.title_count != 1 or not title:
        errors.append("Page must contain exactly one non-empty title element.")

    if len(parser.meta_descriptions) != 1 or not parser.meta_descriptions[0]:
        errors.append("Page must contain exactly one non-empty meta description.")
    elif len(parser.meta_descriptions[0]) > 180:
        errors.append("Meta description is longer than 180 characters.")

    h1_text = [" ".join(parts).strip() for parts in parser.h1_parts]
    if len(h1_text) != 1 or not h1_text[0]:
        errors.append("Page must contain exactly one non-empty H1 heading.")

    if not parser.json_ld_parts:
        errors.append("Page must contain a JSON-LD block.")
    for index, parts in enumerate(parser.json_ld_parts, start=1):
        try:
            data = json.loads("".join(parts).strip())
        except json.JSONDecodeError as exc:
            errors.append(f"JSON-LD block {index} is invalid JSON: {exc.msg}.")
            continue
        if not isinstance(data, dict):
            errors.append(f"JSON-LD block {index} must contain an object.")
            continue
        for required in ("@context", "@type", "name", "description"):
            if not data.get(required):
                errors.append(f"JSON-LD block {index} is missing {required}.")

    for element_id in sorted(parser.duplicate_ids):
        errors.append(f"Duplicate id attribute: {element_id}.")

    for src, alt in parser.images:
        if not alt or not alt.strip():
            errors.append(f"Image is missing descriptive alt text: {src or '(no src)' }.")

    if parser.external_scripts:
        errors.append("External JavaScript is not allowed on the static product site.")
    if parser.external_styles:
        errors.append("External stylesheets are not allowed; use the local product-site stylesheet.")

    for href in parser.links:
        parsed = urlsplit(href)
        if parsed.scheme in ("http", "https", "mailto", "tel", "data") or href.startswith("//"):
            continue
        if href.startswith("#"):
            target = href[1:]
            if target and target not in parser.ids:
                errors.append(f"Broken in-page fragment link: {href}.")
            continue
        relative = parsed.path
        if not relative:
            continue
        target_path = (page_path.parent / relative).resolve()
        root = site_root.resolve()
        try:
            target_path.relative_to(root)
        except ValueError:
            errors.append(f"Local link escapes product-site: {href}.")
            continue
        if not target_path.exists():
            errors.append(f"Missing local link target: {href}.")

    lower_html = html.lower()
    for marker in ("example.com", "your-domain", "todo", "tbd"):
        if marker in lower_html:
            errors.append(f"Unresolved placeholder text found: {marker}.")
    return errors


def validate_site(site_root: Path) -> list[str]:
    if not site_root.exists() or not site_root.is_dir():
        return [f"Product-site directory does not exist: {site_root}"]
    if not (site_root / "index.html").is_file():
        return ["Product site must contain product-site/index.html."]
    pages = sorted(site_root.rglob("*.html"))
    if not pages:
        return ["No HTML pages were found in product-site."]

    errors: list[str] = []
    for page_path in pages:
        try:
            html = page_path.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError) as exc:
            errors.append(f"{page_path.relative_to(site_root)}: unable to read page: {exc}")
            continue
        for error in validate_html(html, page_path, site_root):
            errors.append(f"{page_path.relative_to(site_root)}: {error}")
    return errors


def main() -> int:
    repository_root = Path(__file__).resolve().parents[1]
    site_root = repository_root / "product-site"
    errors = validate_site(site_root)
    if errors:
        print("Product-site validation failed:")
        for error in errors:
            print(f"- {error}")
        return 1
    print(f"Product-site validation passed: {len(list(site_root.rglob('*.html')))} HTML pages checked.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
