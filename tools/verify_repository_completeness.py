#!/usr/bin/env python3
"""Validate the repository's machine-readable completeness contract."""
from __future__ import annotations
import json
import re
import sys
from pathlib import Path, PurePosixPath
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[1]
PROFILE_PATH = ROOT / "repository-completeness.v1.json"
LINK_RE = re.compile(r"(?<!!)\[[^\]]+\]\(([^)]+)\)")


class ProfileError(Exception):
    """A repository profile violates its local contract."""


def require_string(value: object, label: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ProfileError(f"{label}: expected a non-empty string")
    return value


def require_string_list(value: object, label: str) -> list[str]:
    if not isinstance(value, list) or any(
        not isinstance(item, str) or not item.strip() for item in value
    ):
        raise ProfileError(f"{label}: expected an array of non-empty strings")
    if len(value) != len(set(value)):
        raise ProfileError(f"{label}: duplicate entries are not allowed")
    return value


def local_path(root: Path, raw: str, label: str) -> Path:
    path = PurePosixPath(raw)
    if path.is_absolute() or ".." in path.parts:
        raise ProfileError(f"{label}: path must stay inside the repository: {raw}")
    target = root.joinpath(*path.parts).resolve()
    try:
        target.relative_to(root.resolve())
    except ValueError as exc:
        raise ProfileError(f"{label}: path escapes repository: {raw}") from exc
    return target


def check_markdown_links(root: Path, relative_doc: str) -> int:
    doc_path = local_path(root, relative_doc, "profile_document")
    content = doc_path.read_text(encoding="utf-8")
    checked = 0
    for match in LINK_RE.finditer(content):
        destination = match.group(1).strip()
        if destination.startswith("<") and destination.endswith(">"):
            destination = destination[1:-1]
        parsed = urlsplit(destination)
        if parsed.scheme or parsed.netloc or not parsed.path:
            continue
        decoded = unquote(parsed.path)
        if decoded.startswith("/"):
            candidate = local_path(root, decoded.lstrip("/"), "markdown link")
        else:
            candidate = (doc_path.parent / decoded).resolve()
            try:
                candidate.relative_to(root.resolve())
            except ValueError as exc:
                raise ProfileError(
                    f"markdown link escapes repository: {destination}"
                ) from exc
        checked += 1
        if not candidate.exists():
            raise ProfileError(f"broken local link in {relative_doc}: {destination}")
    return checked


def main() -> int:
    try:
        data = json.loads(PROFILE_PATH.read_text(encoding="utf-8"))
        if not isinstance(data, dict):
            raise ProfileError("profile root must be a JSON object")
        if data.get("schema_version") != 1:
            raise ProfileError("schema_version must equal 1")
        repository = require_string(data.get("repository"), "repository")
        if repository.count("/") != 1:
            raise ProfileError("repository must use owner/name form")
        require_string(data.get("purpose"), "purpose")
        entry_points = require_string_list(data.get("entry_points"), "entry_points")
        directories = require_string_list(
            data.get("required_directories"), "required_directories"
        )
        profile_doc = require_string(data.get("profile_document"), "profile_document")
        verifier = require_string(data.get("verifier"), "verifier")
        validation_workflow = require_string(
            data.get("validation_workflow"), "validation_workflow"
        )

        checked_files = 0
        for raw in [*entry_points, profile_doc, verifier]:
            if not local_path(ROOT, raw, "required file").is_file():
                raise ProfileError(f"required file is missing: {raw}")
            checked_files += 1

        checked_directories = 0
        for raw in directories:
            if not local_path(ROOT, raw, "required directory").is_dir():
                raise ProfileError(f"required directory is missing: {raw}")
            checked_directories += 1

        contracts = data.get("workflow_contracts")
        if not isinstance(contracts, dict) or not contracts:
            raise ProfileError("workflow_contracts must be a non-empty object")
        workflow_paths: list[str] = []
        for category, values in contracts.items():
            workflow_paths.extend(
                require_string_list(values, f"workflow_contracts.{category}")
            )
        if validation_workflow not in workflow_paths:
            raise ProfileError(
                "validation_workflow must also appear in workflow_contracts"
            )
        if len(workflow_paths) != len(set(workflow_paths)):
            raise ProfileError("a workflow must appear in only one contract category")

        for raw in workflow_paths:
            if not raw.startswith(".github/workflows/"):
                raise ProfileError(f"workflow path is outside .github/workflows: {raw}")
            if Path(raw).suffix not in {".yml", ".yaml"}:
                raise ProfileError(f"workflow must be YAML: {raw}")
            if not local_path(ROOT, raw, "workflow").is_file():
                raise ProfileError(f"workflow is missing: {raw}")

        link_count = check_markdown_links(ROOT, profile_doc)
        print(
            f"{repository}: OK — {checked_files} required files, "
            f"{checked_directories} directories, {len(workflow_paths)} workflows, "
            f"{link_count} local handbook links."
        )
        print("Scope: structural/profile integrity only; product readiness remains evidence-gated.")
        return 0
    except (OSError, json.JSONDecodeError, ProfileError) as exc:
        print(f"repository-completeness: FAIL — {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
