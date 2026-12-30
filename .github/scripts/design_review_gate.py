#!/usr/bin/env python3
"""Fail a UI-changing PR when the design-review attestation is incomplete."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

CHECKLIST_START = "<!-- DESIGN_REVIEW_CHECKLIST:START -->"
CHECKLIST_END = "<!-- DESIGN_REVIEW_CHECKLIST:END -->"
REQUIRED_IDS = tuple(f"DR-{number:02d}" for number in range(1, 9))
UI_DIRECTORIES = {
    "desktop", "ui", "web", "frontend", "mobile-dak", "control-center",
    "site", "website", "uiux", "visual-atlas", "themes", "screens",
    "studio", "workbench", "mora", "shell", "launcher", "gallery", "mobile",
}
UI_EXTENSIONS = {
    ".css", ".scss", ".sass", ".less", ".html", ".htm", ".qml", ".qss",
    ".ui", ".xaml", ".tsx", ".jsx", ".vue", ".svelte", ".svg", ".png",
    ".jpg", ".jpeg", ".webp", ".avif", ".ico",
}


def is_ui_path(raw_path: str) -> bool:
    path = Path(raw_path.strip().replace("\\", "/"))
    parts = {part.lower() for part in path.parts}
    return bool(parts & UI_DIRECTORIES) or path.suffix.lower() in UI_EXTENSIONS


def checklist_block(body: str) -> str | None:
    start = body.find(CHECKLIST_START)
    end = body.find(CHECKLIST_END)
    if start < 0 or end < 0 or end <= start:
        return None
    return body[start + len(CHECKLIST_START):end]


def missing_checklist_items(body: str) -> list[str]:
    block = checklist_block(body)
    if block is None:
        return list(REQUIRED_IDS)
    missing = []
    for item_id in REQUIRED_IDS:
        checked = re.search(
            rf"(?mi)^-\s*\[x\]\s*\*\*{re.escape(item_id)}\b",
            block,
        )
        if not checked:
            missing.append(item_id)
    return missing


def requires_design_review(paths: list[str], body: str) -> bool:
    explicit_ui = re.search(
        r"(?mi)^\*\*Design impact:\*\*\s*UI\b", body
    )
    return bool(explicit_ui) or any(is_ui_path(path) for path in paths)


def defer_design_review_for_draft(pull_request: dict) -> bool:
    """Defer human design attestation only while a PR is explicitly a draft."""
    return pull_request.get("draft") is True


def self_test() -> None:
    assert defer_design_review_for_draft({"draft": True})
    assert not defer_design_review_for_draft({"draft": False})
    assert not defer_design_review_for_draft({})
    assert is_ui_path("desktop/workbench.py")
    assert is_ui_path("apps/desktop/main_window.cpp")
    assert is_ui_path("src/panels/settings.qml")
    assert is_ui_path("docs/visual-atlas/index.md")
    assert is_ui_path("assets/hero.svg")
    assert is_ui_path("mora/window.cpp")
    assert is_ui_path("studio/editor.py")
    assert not is_ui_path("src/lexer.c")
    assert not is_ui_path("tests/parser_test.py")

    complete = "\n".join(
        f"- [x] **{item_id}** reviewed" for item_id in REQUIRED_IDS
    )
    body = (
        "**Design impact:** UI\n"
        + CHECKLIST_START + "\n" + complete + "\n" + CHECKLIST_END
    )
    assert requires_design_review(["src/panel.qml"], body)
    assert missing_checklist_items(body) == []
    unchecked = body.replace("- [x] **DR-04**", "- [ ] **DR-04**")
    assert missing_checklist_items(unchecked) == ["DR-04"]
    assert not requires_design_review(["src/lexer.c"], "**Design impact:** None")
    print("design-review-gate self-test: PASS")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--event", type=Path)
    parser.add_argument("--files", type=Path)
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args()

    if args.self_test:
        self_test()
        return 0
    if args.event is None or args.files is None:
        parser.error("--event and --files are required unless --self-test is used")

    event = json.loads(args.event.read_text(encoding="utf-8"))
    pull_request = event.get("pull_request", {})
    if defer_design_review_for_draft(pull_request):
        print("Draft PR: human design attestation is deferred until the PR is marked ready for review.")
        return 0
    body = pull_request.get("body") or ""
    paths = [
        line.strip()
        for line in args.files.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]

    if not requires_design_review(paths, body):
        print("No UI surface detected; design-review attestation is not applicable.")
        return 0

    missing = missing_checklist_items(body)
    if missing:
        print("::error::Design review is incomplete. Check every required item in the marked PR checklist.")
        print("Missing or unchecked items: " + ", ".join(missing))
        print("See DESIGN_REVIEW.md for acceptance criteria and evidence requirements.")
        return 1

    ui_paths = [path for path in paths if is_ui_path(path)]
    print(
        f"Design review attestation passed for {len(ui_paths)} detected UI file(s). "
        "Human review of contrast, behavior and visual evidence is still required."
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
