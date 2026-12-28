#!/usr/bin/env python3
"""Fail-closed UI quality and legacy-workstation regression gate."""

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
    "desktop", "desktop-native", "ui", "web", "frontend", "mobile",
    "mobile-dak", "control-center", "control_center", "site", "website",
    "studio", "workbench", "mora", "launcher", "gallery", "screens",
    "views", "components", "themes", "theme", "ui-foundry", "web-surfaces",
    "native_gui", "visual-atlas", "design-system",
}
UI_SOURCE_EXTENSIONS = {
    ".css", ".scss", ".sass", ".less", ".html", ".htm", ".qml", ".qss",
    ".ui", ".xaml", ".slint", ".tsx", ".jsx", ".vue", ".svelte", ".svg",
    ".png", ".jpg", ".jpeg", ".webp", ".avif", ".ico", ".py", ".js",
    ".mjs", ".ts", ".cpp", ".cc", ".cxx", ".hpp", ".h", ".c", ".rs", ".rpr",
}
UI_FILENAME = re.compile(
    r"(?i)(^|[-_])(ui|ux|gui|window|mainwindow|main_window|desktop|shell|"
    r"view|screen|panel|theme|motion|visual|layout)([-_.]|$)"
)
THEME_CONFIG_PATH = re.compile(r"(?i)(^|/)(design-system|tokens|themes?)(/|$)")
IMAGE_EXTENSIONS = {".png", ".jpg", ".jpeg", ".webp", ".avif"}
SCREENSHOT_PATH = re.compile(
    r"(?i)(^|/)(screenshots?|visual-evidence|ui-evidence|before-after)(/|$)"
)
IMAGE_MARKDOWN = re.compile(r"!\[[^\]]*\]\(\s*https?://[^)\s]+\s*\)", re.I)
IMAGE_ATTACHMENT_URL = re.compile(
    r"https?://(?:github\.com/user-attachments/assets|user-images\.githubusercontent\.com)/",
    re.I,
)
LEGACY_UI_SIGNATURES = (
    "Processor Systems Workstation",
    "CPU CAPABILITY SCAN",
    "RUN PROCESSOR SUITE",
    "REVIEW SOURCE FILE",
    "09-pytyliki-workbench.svg",
)
LEGACY_PATHS = {
    "pytyliki": (
        "src/win_gui.c",
        "src/ui_ux_policy.h",
        "src/mora_theme.h",
        "tests/test_ui_ux_40026.c",
        "ui/2027/pytyliki_view.rpr",
        "automation/reaper/workstation_view.rpr",
        "automation/reaper/workstation_view_tests.rpr",
        "automation/reaper/workstation_affect_profile.rpr",
        "automation/reaper/workstation_affect_profile_tests.rpr",
        "assets/pytyliki-workstation-preview.svg",
        "assets/screenshots/pytyliki-workstation.png",
        "docs/engineering/next10/workstation-view-v1.md",
        "docs/engineering/next10/workstation-shell.md",
        "docs/engineering/next10/pytyliki-teal-industrial-theme.md",
    ),
    "dak": (
        "projects/pytyliki/src/win_gui.c",
        "projects/pytyliki/src/ui_ux_policy.h",
        "projects/pytyliki/src/mora_theme.h",
        "projects/pytyliki/tests/test_ui_ux_40026.c",
        "projects/pytyliki/assets/pytyliki-workstation-preview.svg",
        "projects/pytyliki/assets/screenshots/pytyliki-workstation.png",
        "projects/pytyliki/assets/pytyliki-hero.svg",
        "assets/illustrations/porog/artworks/09-pytyliki-workbench.svg",
    ),
    "reaper": ("ui/2027/pytyliki_view.rpr",),
    "ventusample": ("assets/pytyliki-audio-meters-preview.svg",),
}


def normalized_path(raw_path: str) -> str:
    return raw_path.strip().replace("\\", "/").lstrip("./").lower()


def is_ui_path(raw_path: str) -> bool:
    normalized = normalized_path(raw_path)
    path = Path(raw_path.replace("\\", "/"))
    parts = {part.lower() for part in path.parts}
    if normalized.startswith(".github/scripts/") or path.name.lower() == "ui_quality_gate.py":
        return False
    if parts & {"tests", "test", "fixtures"}:
        return False
    if parts & UI_DIRECTORIES:
        return True
    suffix = path.suffix.lower()
    if suffix == ".rpr":
        return "ui" in parts or "views" in parts or bool(
            re.search(r"(?i)(^|/)pytyliki_view\.rpr$", raw_path.replace("\\", "/"))
        )
    if suffix in {
        ".html", ".htm", ".css", ".scss", ".sass", ".less", ".qml", ".qss",
        ".ui", ".xaml", ".slint", ".tsx", ".jsx", ".vue", ".svelte",
        ".svg", ".png", ".jpg", ".jpeg", ".webp", ".avif", ".ico",
    }:
        return True
    if suffix in UI_SOURCE_EXTENSIONS and UI_FILENAME.search(path.name):
        return True
    if suffix == ".json" and (
        THEME_CONFIG_PATH.search(raw_path.replace("\\", "/"))
        or "porog/manifest.json" in normalized_path(raw_path)
    ):
        return True
    return False


def is_visual_change(raw_path: str) -> bool:
    if not is_ui_path(raw_path):
        return False
    suffix = Path(raw_path).suffix.lower()
    if suffix in {".md", ".rst", ".txt"}:
        return False
    return suffix in UI_SOURCE_EXTENSIONS or (
        suffix == ".json" and (
            bool(THEME_CONFIG_PATH.search(raw_path.replace("\\", "/")))
            or "porog/manifest.json" in normalized_path(raw_path)
        )
    )


def is_screenshot_path(raw_path: str) -> bool:
    path = Path(raw_path.replace("\\", "/"))
    return path.suffix.lower() in IMAGE_EXTENSIONS and bool(
        SCREENSHOT_PATH.search(raw_path.replace("\\", "/"))
    )


def legacy_path_reason(repository: str, raw_path: str) -> str | None:
    repo = repository.rsplit("/", 1)[-1].lower()
    path = normalized_path(raw_path)
    if path in {item.lower() for item in LEGACY_PATHS.get(repo, ())}:
        return f"retired workstation UI path is forbidden: {raw_path}"
    return None


def legacy_content_reasons(raw_path: str, root: Path) -> list[str]:
    path = root / raw_path
    suffix = path.suffix.lower()
    scan_extensions = UI_SOURCE_EXTENSIONS | {".json"}
    if not path.is_file() or suffix not in scan_extensions:
        return []
    try:
        if path.stat().st_size > 2_000_000:
            return []
        content = path.read_text(encoding="utf-8", errors="ignore")
    except OSError:
        return []
    folded = content.casefold()
    return [
        f"retired UI fingerprint {signature!r} found in {raw_path}"
        for signature in LEGACY_UI_SIGNATURES
        if signature.casefold() in folded
    ]


def parse_changes(files_path: Path, metadata_path: Path | None) -> list[dict[str, str]]:
    if metadata_path and metadata_path.is_file():
        payload = json.loads(metadata_path.read_text(encoding="utf-8"))
        return [
            {
                "filename": str(item.get("filename", "")),
                "status": str(item.get("status", "modified")),
                "previous_filename": str(item.get("previous_filename", "")),
            }
            for item in payload
            if item.get("filename")
        ]
    return [
        {"filename": line.strip(), "status": "modified", "previous_filename": ""}
        for line in files_path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]


def checklist_block(body: str) -> str | None:
    start = body.find(CHECKLIST_START)
    end = body.find(CHECKLIST_END)
    if start < 0 or end < 0 or end <= start:
        return None
    return body[start + len(CHECKLIST_START):end]


def missing_review_ids(body: str) -> list[str]:
    block = checklist_block(body)
    if block is None:
        return list(REQUIRED_IDS)
    return [
        item_id for item_id in REQUIRED_IDS
        if not re.search(
            rf"(?mi)^-\s*\[x\]\s*\*\*{re.escape(item_id)}\b", block
        )
    ]


def has_screenshot_evidence(body: str, changes: list[dict[str, str]]) -> bool:
    if IMAGE_MARKDOWN.search(body) or IMAGE_ATTACHMENT_URL.search(body):
        return True
    return any(
        is_screenshot_path(item["filename"])
        and item.get("status", "modified") != "removed"
        for item in changes
    )


def has_approved_review(reviews_path: Path | None, event: dict) -> bool:
    """Require approval from a non-author reviewer on the exact PR head commit."""
    if reviews_path is None or not reviews_path.is_file():
        return False
    try:
        reviews = json.loads(reviews_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return False
    pull_request = event.get("pull_request", {})
    head_sha = pull_request.get("head", {}).get("sha")
    author = pull_request.get("user", {}).get("login")
    if not head_sha or not author or not isinstance(reviews, list):
        return False
    for review in reviews:
        reviewer_info = review.get("user") or {}
        reviewer = reviewer_info.get("login")
        if (
            review.get("state") == "APPROVED"
            and review.get("commit_id") == head_sha
            and reviewer_info.get("type") == "User"
            and reviewer
            and reviewer != author
        ):
            return True
    return False


def self_test() -> None:
    assert is_ui_path("desktop/workbench.py")
    assert is_ui_path("src/mainwindow.cpp")
    assert is_ui_path("src/ui_ux.cpp")
    assert is_ui_path("apps/desktop/main_window.cpp")
    assert is_ui_path("assets/hero.svg")
    assert is_ui_path("design-system/tokens/colors.json")
    assert is_ui_path("ui/2027/pytyliki_view.rpr")
    assert not is_ui_path("src/lexer.c")
    assert not is_ui_path("tests/test_ui_layout.py")
    assert not is_ui_path(".github/scripts/ui_quality_gate.py")
    assert not is_visual_change(".github/scripts/ui_quality_gate.py")
    assert is_ui_path("assets/illustrations/porog/manifest.json")
    assert not is_visual_change("assets/illustrations/porog/manifest.json")
    assert not is_visual_change("docs/UI_UX_SYSTEM.md")
    assert legacy_path_reason("Ivan-VHS/Pytyliki", "src/win_gui.c")
    assert legacy_path_reason("Ivan-VHS/DAK", "projects/pytyliki/assets/pytyliki-hero.svg")
    body = CHECKLIST_START + "\n" + "\n".join(
        f"- [x] **{item_id}** reviewed" for item_id in REQUIRED_IDS
    ) + "\n" + CHECKLIST_END + "\n\n![Desktop evidence](https://github.com/user-attachments/assets/example)"
    assert missing_review_ids(body) == []
    sample_changes = [{"filename": "desktop/main.py", "status": "modified"}]
    assert has_screenshot_evidence(body, sample_changes)
    without_image = body.replace(
        "![Desktop evidence](https://github.com/user-attachments/assets/example)", ""
    )
    assert not has_screenshot_evidence(without_image, sample_changes)
    assert missing_review_ids(body.replace("- [x] **DR-04**", "- [ ] **DR-04**"))
    event = {"pull_request": {"head": {"sha": "abc123"}, "user": {"login": "author"}}}
    import tempfile
    with tempfile.TemporaryDirectory() as directory:
        reviews_path = Path(directory) / "reviews.json"
        reviews_path.write_text(json.dumps([
            {"state": "APPROVED", "commit_id": "abc123", "user": {"login": "reviewer", "type": "User"}}
        ]), encoding="utf-8")
        assert has_approved_review(reviews_path, event)
        reviews_path.write_text(json.dumps([
            {"state": "APPROVED", "commit_id": "oldsha", "user": {"login": "reviewer", "type": "User"}}
        ]), encoding="utf-8")
        assert not has_approved_review(reviews_path, event)
        reviews_path.write_text(json.dumps([
            {"state": "APPROVED", "commit_id": "abc123", "user": {"login": "author", "type": "User"}}
        ]), encoding="utf-8")
        assert not has_approved_review(reviews_path, event)
    print("ui-quality-gate self-test: PASS")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--event", type=Path)
    parser.add_argument("--files", type=Path)
    parser.add_argument("--metadata", type=Path)
    parser.add_argument("--reviews", type=Path)
    parser.add_argument("--root", type=Path, default=Path("."))
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args()
    if args.self_test:
        self_test()
        return 0
    if args.event is None or args.files is None:
        parser.error("--event and --files are required unless --self-test is used")

    event = json.loads(args.event.read_text(encoding="utf-8"))
    repository = (
        event.get("repository", {}).get("full_name")
        or event.get("repository", {}).get("name")
        or ""
    )
    body = event.get("pull_request", {}).get("body") or ""
    changes = parse_changes(args.files, args.metadata)
    root = args.root.resolve()

    violations: list[str] = []
    visual_changes = [
        item for item in changes
        if item.get("status") != "removed" and is_visual_change(item["filename"])
    ]
    for item in changes:
        if item.get("status") == "removed":
            continue
        reason = legacy_path_reason(repository, item["filename"])
        if reason:
            violations.append(reason)
        previous = item.get("previous_filename", "")
        if previous and legacy_path_reason(repository, previous):
            violations.append(
                f"legacy UI artifact was renamed instead of retired: "
                f"{previous} -> {item['filename']}"
            )
        if is_ui_path(item["filename"]):
            violations.extend(legacy_content_reasons(item["filename"], root))

    if visual_changes:
        missing = missing_review_ids(body)
        if missing:
            violations.append(
                "UI change is missing checked design-review attestations: "
                + ", ".join(missing)
            )
        if not has_screenshot_evidence(body, changes):
            violations.append(
                "UI change has no screenshot evidence. Attach a screenshot of the "
                "running application for the changed screen/state, or add it under "
                "a screenshots/ directory."
            )
        if not has_approved_review(args.reviews, event):
            violations.append(
                "UI change has no approval from a non-author reviewer on the current PR head commit."
            )

    if violations:
        print("::error::UI quality gate blocked this pull request.")
        for violation in violations:
            print(f" - {violation}")
        print("See DESIGN_REVIEW.md for the required quality and evidence rules.")
        return 1

    if visual_changes:
        print(
            f"UI quality gate passed: {len(visual_changes)} visible UI source/asset "
            "change(s); legacy signatures absent; review attestations and screenshot evidence present."
        )
    else:
        print("No rendered UI additions/modifications detected; legacy path scan passed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
