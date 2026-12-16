#!/usr/bin/env python3
"""Validate Control Center metadata and keep catalog paths inside the repository."""

import json
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
CATALOG_FILE = Path(__file__).with_name("catalog.json")
EXPECTED_SCHEMA = "ivhs.control-center.v1"
REQUIRED_ASSETS = ("index.html", "styles.css", "app.js")


def repository_path_exists(value: Any) -> bool:
    """Return whether a non-empty relative catalog path resolves inside the repo."""
    if not isinstance(value, str) or not value.strip():
        return False

    candidate = Path(value)
    if candidate.is_absolute():
        return False

    root = ROOT.resolve()
    try:
        resolved = (root / candidate).resolve()
        resolved.relative_to(root)
    except (OSError, RuntimeError, ValueError):
        return False

    # Some catalog entries intentionally point at source directories rather than files.
    return resolved.exists()


def validate_catalog(data: Any) -> list[str]:
    """Return all structural and path errors without raising on malformed JSON shapes."""
    errors: list[str] = []

    if not isinstance(data, dict):
        return ["catalog root must be a JSON object"]

    if data.get("schema") != EXPECTED_SCHEMA:
        errors.append(f"schema must be {EXPECTED_SCHEMA!r}")

    if not isinstance(data.get("repo"), str) or not data["repo"].strip():
        errors.append("repo must be a non-empty string")

    main_application = data.get("mainApplication")
    if not isinstance(main_application, dict):
        errors.append("mainApplication must be a JSON object")
    elif not repository_path_exists(main_application.get("path")):
        errors.append("main application path is empty, missing, or outside the repository")

    groups = data.get("groups")
    if not isinstance(groups, list):
        errors.append("groups must be a JSON array")
    else:
        group_ids: set[str] = set()

        for group_index, group in enumerate(groups):
            group_label = f"groups[{group_index}]"
            if not isinstance(group, dict):
                errors.append(f"{group_label} must be a JSON object")
                continue

            group_id = group.get("id")
            if (
                not isinstance(group_id, str)
                or not group_id.strip()
                or group_id != group_id.strip()
            ):
                errors.append(f"{group_label}.id must be a non-empty trimmed string")
            elif group_id in group_ids:
                errors.append(f"duplicate group id: {group_id}")
            else:
                group_ids.add(group_id)

            items = group.get("items")
            if not isinstance(items, list):
                errors.append(f"{group_label}.items must be a JSON array")
                continue

            for item_index, item in enumerate(items):
                item_label = f"{group_label}.items[{item_index}]"
                if not isinstance(item, dict):
                    errors.append(f"{item_label} must be a JSON object")
                    continue

                path_value = item.get("path")
                if not repository_path_exists(path_value):
                    errors.append(
                        f"{item_label}.path is empty, missing, or outside the repository: "
                        f"{path_value!r}"
                    )

    for asset_name in REQUIRED_ASSETS:
        asset_path = CATALOG_FILE.parent / asset_name
        if not asset_path.is_file():
            errors.append(f"missing Control Center asset: {asset_name}")

    return errors


def main() -> int:
    try:
        data = json.loads(CATALOG_FILE.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        print(f"catalog error: {exc}", file=sys.stderr)
        return 2

    errors = validate_catalog(data)
    if errors:
        for error in errors:
            print(f"ERROR: {error}", file=sys.stderr)
        return 1

    groups = data["groups"]
    item_count = sum(len(group["items"]) for group in groups)
    print(f"Control Center OK: {data['repo']} · {len(groups)} layers · {item_count} entries.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
