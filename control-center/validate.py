#!/usr/bin/env python3
"""Validate Control Center catalogue and the MEMENTO × Ynifed bridge manifest."""
import json
import re
import sys
from pathlib import Path
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[1]
CATALOG_FILE = Path(__file__).with_name("catalog.json")
INTEGRATIONS_FILE = Path(__file__).with_name("integrations.json")
STATUS_VALUES = {"primary", "host", "partial", "docs", "tool"}
OWNER_STATUS_VALUES = {"implemented", "alpha", "partial", "not_supported", "contract"}
SAM_STATUS_VALUES = {"implemented", "partial", "contract", "planned", "not_supported"}
LINK_KEYS = {"repo", "readme", "architecture", "actions", "releases", "security"}
SOURCE_REPOSITORIES = {"Ivan-VHS/SAM", "Ivan-VHS/Reaper"}


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate JSON key: " + key)
        result[key] = value
    return result


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique_object)


def text_value(value, label, errors):
    if not isinstance(value, str) or not value.strip():
        errors.append(label + " must be a non-empty string")
        return False
    return True


def safe_repo_path(value, label, errors, must_exist=True):
    if not text_value(value, label, errors):
        return False
    if "\\" in value or "\x00" in value or value.startswith("/"):
        errors.append(label + " must be a repository-relative path")
        return False
    parts = value.split("/")
    if any(part in ("", ".", "..") or ":" in part for part in parts):
        errors.append(label + " contains an unsafe path segment")
        return False

    candidate = ROOT.joinpath(*parts).resolve()
    try:
        candidate.relative_to(ROOT)
    except ValueError:
        errors.append(label + " resolves outside the repository")
        return False
    if must_exist and not candidate.exists():
        errors.append(label + " does not exist: " + value)
        return False
    return True


def safe_github_link(value, repository, label, errors):
    if not text_value(value, label, errors):
        return False
    try:
        parsed = urlsplit(value)
    except ValueError:
        errors.append(label + " is not a valid URL")
        return False

    root = "/" + repository
    decoded_path = unquote(parsed.path)
    path = decoded_path.rstrip("/")
    segments = decoded_path.split("/")
    unsafe_path = (
        "\\" in decoded_path
        or "\x00" in decoded_path
        or any(part in (".", "..") for part in segments)
        or any(not part for part in segments[1:-1])
    )
    valid = (
        not unsafe_path
        and parsed.scheme == "https"
        and parsed.netloc == "github.com"
        and not parsed.query
        and not parsed.fragment
        and (path == root or path.startswith(root + "/"))
    )
    if not valid:
        errors.append(label + " must be an HTTPS URL inside github.com/" + repository)
        return False
    return True


def safe_source_link(value, label, errors):
    if not text_value(value, label, errors):
        return False
    try:
        parsed = urlsplit(value)
    except ValueError:
        errors.append(label + " is not a valid URL")
        return False
    decoded_path = unquote(parsed.path)
    segments = decoded_path.split("/")
    unsafe = (
        "\\" in decoded_path
        or "\x00" in decoded_path
        or any(part in (".", "..") for part in segments)
    )
    repository = "/".join(segments[1:3])
    if (
        unsafe
        or parsed.scheme != "https"
        or parsed.netloc != "github.com"
        or parsed.query
        or parsed.fragment
        or repository not in SOURCE_REPOSITORIES
    ):
        errors.append(label + " must be a safe HTTPS link to a reviewed SAM/Reaper source")
        return False
    return True


def validate_catalog(data, errors):
    if not isinstance(data, dict):
        errors.append("catalog root must be an object")
        return

    for field in ("product", "center", "tagline", "description"):
        text_value(data.get(field), field, errors)

    repository = data.get("repo")
    if not text_value(repository, "repo", errors):
        repository = ""
    elif not re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", repository):
        errors.append("repo must use owner/name form")
        repository = ""

    links = data.get("links")
    if not isinstance(links, dict):
        errors.append("links must be an object")
    elif repository:
        missing = LINK_KEYS.difference(links)
        if missing:
            errors.append("missing links: " + ", ".join(sorted(missing)))
        for key in sorted(LINK_KEYS.intersection(links)):
            safe_github_link(links[key], repository, "links." + key, errors)
        repo_link = links.get("repo")
        if isinstance(repo_link, str):
            parsed = urlsplit(repo_link)
            if parsed.path.rstrip("/") != "/" + repository:
                errors.append("links.repo must point to the exact repository root")

    main = data.get("mainApplication")
    if not isinstance(main, dict):
        errors.append("mainApplication must be an object")
    else:
        text_value(main.get("name"), "mainApplication.name", errors)
        text_value(main.get("role"), "mainApplication.role", errors)
        safe_repo_path(main.get("path"), "mainApplication.path", errors)
        if main.get("status") not in STATUS_VALUES:
            errors.append("mainApplication.status is not recognized")

    groups = data.get("groups")
    if not isinstance(groups, list) or not groups:
        errors.append("groups must be a non-empty array")
        return

    seen_ids = set()
    for group_index, group in enumerate(groups):
        prefix = "groups[" + str(group_index) + "]"
        if not isinstance(group, dict):
            errors.append(prefix + " must be an object")
            continue
        group_id = group.get("id")
        text_value(group_id, prefix + ".id", errors)
        text_value(group.get("title"), prefix + ".title", errors)
        if isinstance(group_id, str):
            if not re.fullmatch(r"[a-z][a-z0-9_-]*", group_id):
                errors.append(prefix + ".id must be a lowercase identifier")
            if group_id in seen_ids:
                errors.append("duplicate group id: " + group_id)
            seen_ids.add(group_id)

        items = group.get("items")
        if not isinstance(items, list):
            errors.append(prefix + ".items must be an array")
            continue
        for item_index, item in enumerate(items):
            item_prefix = prefix + ".items[" + str(item_index) + "]"
            if not isinstance(item, dict):
                errors.append(item_prefix + " must be an object")
                continue
            text_value(item.get("name"), item_prefix + ".name", errors)
            text_value(item.get("detail"), item_prefix + ".detail", errors)
            safe_repo_path(item.get("path"), item_prefix + ".path", errors)
            if item.get("status") not in STATUS_VALUES:
                errors.append(item_prefix + ".status is not recognized")


def validate_integrations(data, errors):
    if not isinstance(data, dict):
        errors.append("integrations root must be an object")
        return
    if data.get("schema") != "sam.knowledge-bridge.v1":
        errors.append("integrations schema must be sam.knowledge-bridge.v1")
    for key in ("title", "summary", "intro"):
        text_value(data.get(key), "integrations." + key, errors)

    systems = data.get("systems")
    if not isinstance(systems, list) or len(systems) != 2:
        errors.append("integrations.systems must contain exactly MEMENTO and Ynifed")
        return
    seen_systems = set()
    for index, system in enumerate(systems):
        prefix = "systems[" + str(index) + "]"
        if not isinstance(system, dict):
            errors.append(prefix + " must be an object")
            continue
        for key in ("id", "name", "role", "summary"):
            text_value(system.get(key), prefix + "." + key, errors)
        system_id = system.get("id")
        if system_id not in {"memento", "ynifed"} or system_id in seen_systems:
            errors.append(prefix + ".id must be unique and equal memento or ynifed")
        seen_systems.add(system_id)
        if system.get("ownerStatus") not in OWNER_STATUS_VALUES:
            errors.append(prefix + ".ownerStatus is not recognized")
        if system.get("samStatus") not in SAM_STATUS_VALUES:
            errors.append(prefix + ".samStatus is not recognized")

        capabilities = system.get("capabilities")
        if not isinstance(capabilities, list) or not capabilities:
            errors.append(prefix + ".capabilities must be a non-empty array")
            capabilities = []
        capability_ids = set()
        for capability_index, capability in enumerate(capabilities):
            item_prefix = prefix + ".capabilities[" + str(capability_index) + "]"
            if not isinstance(capability, dict):
                errors.append(item_prefix + " must be an object")
                continue
            for key in ("id", "title", "detail"):
                text_value(capability.get(key), item_prefix + "." + key, errors)
            capability_id = capability.get("id")
            if capability_id in capability_ids:
                errors.append(item_prefix + ".id must be unique within its system")
            capability_ids.add(capability_id)
            if capability.get("ownerStatus") not in OWNER_STATUS_VALUES:
                errors.append(item_prefix + ".ownerStatus is not recognized")
            if capability.get("samStatus") not in SAM_STATUS_VALUES:
                errors.append(item_prefix + ".samStatus is not recognized")

        source_links = system.get("sourceLinks")
        if not isinstance(source_links, list) or not source_links:
            errors.append(prefix + ".sourceLinks must be a non-empty array")
            continue
        for source_index, source in enumerate(source_links):
            source_prefix = prefix + ".sourceLinks[" + str(source_index) + "]"
            if not isinstance(source, dict):
                errors.append(source_prefix + " must be an object")
                continue
            text_value(source.get("label"), source_prefix + ".label", errors)
            safe_source_link(source.get("url"), source_prefix + ".url", errors)

    flows = data.get("flows")
    if not isinstance(flows, list) or len(flows) < 3:
        errors.append("integrations.flows must contain at least three steps")
    else:
        for index, step in enumerate(flows):
            prefix = "flows[" + str(index) + "]"
            if not isinstance(step, dict):
                errors.append(prefix + " must be an object")
                continue
            for key in ("title", "owner", "detail"):
                text_value(step.get(key), prefix + "." + key, errors)

    boundaries = data.get("boundaries")
    if not isinstance(boundaries, list) or not boundaries:
        errors.append("integrations.boundaries must be a non-empty array")
    else:
        for index, boundary in enumerate(boundaries):
            text_value(boundary, "boundaries[" + str(index) + "]", errors)


def main():
    errors = []
    try:
        catalog = read_json(CATALOG_FILE)
        integrations = read_json(INTEGRATIONS_FILE)
    except (OSError, ValueError, json.JSONDecodeError) as error:
        print("Control Center JSON error: " + str(error), file=sys.stderr)
        return 2

    validate_catalog(data, errors)
    for asset in ("index.html", "styles.css", "app.js", "live.css", "live-app.js", "server.py", "test_server.py", "README.md", "OPERATIONS_MATRIX.md"):
        if not (CATALOG_FILE.parent / asset).is_file():
            errors.append("missing Control Center asset: " + asset)

    if errors:
        for error in errors:
            print("ERROR: " + error, file=sys.stderr)
        return 1

    group_count = len(catalog["groups"])
    item_count = sum(len(group["items"]) for group in catalog["groups"])
    print("Control Center OK: {} · {} layers · {} entries · {} bridged systems.".format(
        catalog["repo"], group_count, item_count, len(integrations["systems"])
    ))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
