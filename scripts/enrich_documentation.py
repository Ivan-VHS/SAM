#!/usr/bin/env python3
"""Add source-derived reader guides to repository Markdown documents."""
from __future__ import annotations

import os
import re
import unicodedata
from pathlib import Path
from urllib.parse import quote

ROOT = Path(__file__).resolve().parents[1]
EXTENSIONS = {".md", ".mdx"}
SKIP_DIRS = {
    ".git", ".venv", "venv", "node_modules", "__pycache__",
    "build", "dist", "target", "vendor", "third_party",
    "third-party", "external", "generated",
}
LEGAL_NAMES = {
    "LICENSE", "COPYING", "NOTICE", "THIRD_PARTY_NOTICES",
    "COPYRIGHT", "COPYRIGHT_NOTICE",
}
START = "<!-- IVHS-DOCUMENT-GUIDE:START -->"
END = "<!-- IVHS-DOCUMENT-GUIDE:END -->"
ENTRY_POINTS = (
    "README.md", "ARCHITECTURE.md", "GETTING_STARTED.md",
    "FAQ.md", "SUPPORT.md", "PROJECT_ATLAS.md",
)
PURPOSE_RULES = (
    (("readme",), "Use this page as the project's entry point and first orientation."),
    (("architecture", "system design"), "Use this page to understand system boundaries, components, and how they relate."),
    (("api", "schema", "contract", "protocol", "abi"), "Use this page when implementing or reviewing an interface, data shape, or compatibility boundary."),
    (("getting started", "quick start", "installation", "install", "build", "setup"), "Use this page to configure the environment and complete the documented first-use workflow."),
    (("security", "threat", "hardening", "privacy"), "Use this page to understand security assumptions, controls, and operational limits."),
    (("test", "testing", "conformance", "validation", "qa"), "Use this page to plan, run, or interpret verification and conformance checks."),
    (("design", "ui", "ux", "visual", "interaction"), "Use this page to understand the intended visual language, interaction rules, or interface decisions."),
    (("roadmap", "forecast", "milestone"), "Use this page to understand planned work and distinguish current implementation from future intent."),
    (("changelog", "release", "migration"), "Use this page to review release history, compatibility changes, or migration notes."),
    (("faq", "troubleshooting", "support"), "Use this page to answer common questions or diagnose a reported problem."),
    (("research", "theory", "proof", "theorem", "experiment"), "Use this page to inspect research questions, definitions, evidence, and stated limitations."),
    (("contributing", "agents", "development", "engineering"), "Use this page when working on the repository or preparing a change for review."),
    (("training", "curriculum", "learning", "handbook", "method"), "Use this page to follow the learning material and its progression rules."),
)

FENCE = chr(96) * 3

def fence_start(line: str) -> bool:
    return re.match(r"^\s*(" + re.escape(FENCE) + r"|~~~)", line) is not None

def clean_inline(value: str) -> str:
    value = re.sub(r"!\[([^\]]*)\]\([^)]+\)", r"\1", value)
    value = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", value)
    value = re.sub(r"<https?://[^>]+>", "", value)
    value = re.sub(r"<[^>]+>", "", value)
    value = re.sub(chr(96) + "+", "", value)
    value = re.sub(r"[*_~]+", "", value)
    return re.sub(r"\s+", " ", value).strip()

def get_title(text: str, path: Path) -> str:
    in_fence = False
    for line in text.splitlines():
        if fence_start(line):
            in_fence = not in_fence
            continue
        if not in_fence:
            match = re.match(r"^\s{0,3}#\s+(.+?)\s*#*\s*$", line)
            if match:
                return clean_inline(match.group(1))[:100]
    return path.stem.replace("_", " ").replace("-", " ").strip().title()

def get_intro(text: str) -> str:
    paragraph = []
    seen_title = False
    in_fence = False
    for line in text.splitlines():
        if fence_start(line):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        if re.match(r"^\s{0,3}#\s+", line):
            seen_title = True
            continue
        if not seen_title:
            continue
        stripped = line.strip()
        if not stripped:
            if paragraph:
                break
            continue
        if stripped.startswith(("<!--", "|", "![", "<img", "<p", "<div", "---")):
            if paragraph:
                break
            continue
        if stripped.startswith(">"):
            stripped = stripped.lstrip("> ").strip()
        if stripped.startswith(("#", "- ", "* ", "+ ", "1. ", "2. ")):
            if paragraph:
                break
            continue
        paragraph.append(stripped)
        if sum(len(item) for item in paragraph) > 650:
            break
    intro = clean_inline(" ".join(paragraph))
    if not intro:
        return ""
    intro = " ".join(re.split(r"(?<=[.!?])\s+", intro)[:2]).strip()
    return intro[:360].rstrip(" ,;:") + ("…" if len(intro) > 360 else "")

def get_headings(text: str) -> list[str]:
    headings = []
    in_fence = False
    for line in text.splitlines():
        if fence_start(line):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        match = re.match(r"^\s{0,3}#{2,3}\s+(.+?)\s*#*\s*$", line)
        if match:
            heading = clean_inline(match.group(1))
            if heading and "document guide" not in heading.lower():
                headings.append(heading[:90])
    return headings[:8]

def heading_slug(heading: str) -> str:
    value = unicodedata.normalize("NFKC", heading).lower().strip()
    value = re.sub(r"[^\w\s-]", "", value, flags=re.UNICODE)
    value = re.sub(r"[\s_]+", "-", value)
    return re.sub(r"-+", "-", value).strip("-")

def purpose_for(path: Path, title: str) -> str:
    haystack = (path.name + " " + title).lower().replace("_", " ").replace("-", " ")
    for words, purpose in PURPOSE_RULES:
        if any(word in haystack for word in words):
            return purpose
    return "Use this page to understand the topic named in its title and apply the information or rules recorded in its sections."

def related_links(path: Path, root_files: set[str]) -> list[str]:
    links = []
    for name in ENTRY_POINTS:
        if name in root_files and path.as_posix() != name:
            relative = Path(os.path.relpath(ROOT / name, (ROOT / path).parent)).as_posix()
            links.append(f"[{Path(name).stem.replace('_', ' ').title()}]({quote(relative, safe='/.-_~')})")
        if len(links) == 4:
            break
    return links

def safe_mermaid_label(value: str) -> str:
    value = value.replace('"', "'").replace("[", "(").replace("]", ")")
    value = re.sub(r"[\r\n]+", " ", value)
    return value[:44]

def build_guide(path: Path, text: str, root_files: set[str]) -> str:
    title = get_title(text, path)
    intro = get_intro(text)
    headings = get_headings(text)
    out = [START, "> **Document guide**"]
    out.append(f"> **Purpose:** {purpose_for(path, title)}")
    if intro:
        out.append(f"> **Context:** {intro}")
    if headings:
        links = [f"[{h}]({ '#' + heading_slug(h) })" for h in headings[:5]]
        out.append("> **Key sections:** " + " · ".join(links))
    links = related_links(path, root_files)
    if links:
        out.append("> **Project entry points:** " + " · ".join(links))
    if len(headings) >= 2:
        out.extend([
            "",
            "**Reading map** — a navigation outline of this document, not a runtime or execution sequence.",
            "",
            FENCE + "mermaid",
            "flowchart TD",
            f'  doc(["{safe_mermaid_label(title)}"])',
        ])
        previous = "doc"
        for index, heading in enumerate(headings[:7]):
            node = f"section{index}"
            out.append(f'  {previous} --> {node}["{safe_mermaid_label(heading)}"]')
            previous = node
        out.append(FENCE)
    out.append(END)
    return "\n".join(out)

def insert_after_title(text: str, guide: str) -> str:
    lines = text.splitlines()
    insert_at = 0
    in_fence = False
    if lines and lines[0].strip() == "---":
        for index in range(1, len(lines)):
            if lines[index].strip() == "---":
                insert_at = index + 1
                break
    for index, line in enumerate(lines):
        if fence_start(line):
            in_fence = not in_fence
            continue
        if not in_fence and re.match(r"^\s{0,3}#\s+", line):
            insert_at = index + 1
            break
    updated = lines[:insert_at] + ["", guide, ""] + lines[insert_at:]
    return "\n".join(updated).lstrip("\n") + ("\n" if text.endswith("\n") or text else "")

def process_file(path: Path, root_files: set[str]) -> tuple[bool, str]:
    raw = path.read_bytes()
    if len(raw) > 1_500_000:
        return False, "oversize"
    bom = raw.startswith(b"\xef\xbb\xbf")
    try:
        source = raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        return False, "non-utf8"
    newline = "\r\n" if b"\r\n" in raw else "\n"
    normalized = source.replace("\r\n", "\n").replace("\r", "\n")
    if path.stem.upper() in LEGAL_NAMES or path.name.upper() in LEGAL_NAMES:
        return False, "legal"
    if START in normalized and END in normalized:
        normalized = re.sub(re.escape(START) + r".*?" + re.escape(END), "", normalized, flags=re.DOTALL, count=1)
        normalized = re.sub(r"\n{3,}", "\n\n", normalized)
    guide = build_guide(path.relative_to(ROOT), normalized, root_files)
    updated = insert_after_title(normalized, guide)
    encoded = updated.replace("\n", newline).encode("utf-8")
    if bom:
        encoded = b"\xef\xbb\xbf" + encoded
    if encoded == raw:
        return False, "unchanged"
    path.write_bytes(encoded)
    return True, "updated"

def main() -> int:
    root_files = {p.name for p in ROOT.iterdir() if p.is_file()}
    candidates = []
    for path in ROOT.rglob("*"):
        if not path.is_file() or path.suffix.lower() not in EXTENSIONS:
            continue
        if any(part in SKIP_DIRS for part in path.relative_to(ROOT).parts):
            continue
        candidates.append(path)
    updated = skipped = 0
    reasons: dict[str, int] = {}
    failures = []
    for path in sorted(candidates):
        try:
            changed, reason = process_file(path, root_files)
            if changed:
                updated += 1
            else:
                skipped += 1
                reasons[reason] = reasons.get(reason, 0) + 1
        except Exception as exc:
            failures.append(f"{path.relative_to(ROOT)}: {exc}")
    print(f"Scanned: {len(candidates)}; updated: {updated}; skipped: {skipped}")
    if reasons:
        print("Skip reasons: " + ", ".join(f"{key}={value}" for key, value in sorted(reasons.items())))
    if failures:
        print("Failures:")
        for failure in failures[:50]:
            print(" - " + failure)
        print(f"Total failures: {len(failures)}")
        return 1
    return 0

if __name__ == "__main__":
    raise SystemExit(main())


