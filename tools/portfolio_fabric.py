#!/usr/bin/env python3
"""Fail-closed conformance check for SAM's unified thirteen-repository portfolio."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_MAP = ROOT / "portfolio-integration-map.v1.json"
DEFAULT_FLEET = ROOT / ".github" / "federation-repos.json"


def load_json(path: Path) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except OSError as exc:
        raise ValueError(f"cannot read {path}: {exc}") from exc
    except json.JSONDecodeError as exc:
        raise ValueError(f"invalid JSON in {path}:{exc.lineno}:{exc.colno}: {exc.msg}") from exc


def non_empty(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def validate(portfolio: Any, fleet: Any) -> list[str]:
    errors: list[str] = []
    if not isinstance(portfolio, dict):
        return ["portfolio map root must be an object"]
    if not isinstance(fleet, dict):
        return ["fleet registry root must be an object"]

    if portfolio.get("schema") != "ivhs.portfolio-integration-map.v1":
        errors.append("unsupported portfolio map schema")
    if portfolio.get("version") != 1:
        errors.append("portfolio map version must be 1")
    if portfolio.get("control_plane") != "Ivan-VHS/SAM":
        errors.append("SAM must remain the sole repository-delivery control plane")

    inventory = portfolio.get("inventory_basis")
    if not isinstance(inventory, dict):
        errors.append("inventory_basis must be an object")
        inventory = {}
    owner = inventory.get("owner")
    if not non_empty(owner):
        errors.append("inventory_basis.owner must be a non-empty string")
        owner = ""

    raw_repositories = portfolio.get("repositories")
    if not isinstance(raw_repositories, list) or not raw_repositories:
        errors.append("repositories must be a non-empty array")
        raw_repositories = []

    by_id: dict[str, dict[str, Any]] = {}
    by_name: dict[str, str] = {}
    for index, item in enumerate(raw_repositories):
        label = f"repositories[{index}]"
        if not isinstance(item, dict):
            errors.append(f"{label} must be an object")
            continue
        repo_id, full_name = item.get("id"), item.get("repository")
        if not non_empty(repo_id):
            errors.append(f"{label}.id must be a non-empty string")
            continue
        if not non_empty(full_name) or "/" not in full_name:
            errors.append(f"{label}.repository must use owner/name form")
            continue
        repo_owner, repo_name = full_name.split("/", 1)
        if repo_owner != owner:
            errors.append(f"{label} owner must match inventory owner {owner!r}")
        if repo_id != repo_name.casefold():
            errors.append(f"{label}.id must equal lowercase repository name {repo_name.casefold()!r}")
        if repo_id in by_id:
            errors.append(f"duplicate repository id: {repo_id}")
        if full_name.casefold() in by_name:
            errors.append(f"duplicate repository name: {full_name}")
        for field in ("domain", "role"):
            if not non_empty(item.get(field)):
                errors.append(f"{label}.{field} must be a non-empty string")
        owns = item.get("owns")
        if not isinstance(owns, list) or not owns or any(not non_empty(value) for value in owns):
            errors.append(f"{label}.owns must be a non-empty string array")
        by_id[repo_id] = item
        by_name[full_name.casefold()] = repo_id

    declared_count = inventory.get("visible_repository_count")
    if isinstance(declared_count, bool) or not isinstance(declared_count, int):
        errors.append("inventory_basis.visible_repository_count must be an integer")
    elif declared_count != len(by_id):
        errors.append(f"inventory count mismatch: declared {declared_count}, found {len(by_id)}")

    required_domains = {
        "dak": "operating-system",
        "reaper": "language-and-toolchain",
        "sam": "repository-delivery-control",
        "ventusample": "audio-and-dsp",
    }
    for repo_id, domain in required_domains.items():
        item = by_id.get(repo_id)
        if item is None:
            errors.append(f"required capability owner is missing: {repo_id}")
        elif item.get("domain") != domain:
            errors.append(f"{repo_id} must own {domain}")

    raw_families = portfolio.get("consolidation_families")
    if not isinstance(raw_families, list):
        errors.append("consolidation_families must be an array")
        raw_families = []
    families: dict[str, dict[str, Any]] = {}
    for index, family in enumerate(raw_families):
        label = f"consolidation_families[{index}]"
        if not isinstance(family, dict):
            errors.append(f"{label} must be an object")
            continue
        family_id = family.get("id")
        if not non_empty(family_id):
            errors.append(f"{label}.id must be a non-empty string")
            continue
        if family_id in families:
            errors.append(f"duplicate family id: {family_id}")
        members = family.get("members")
        if not isinstance(members, list) or not members:
            errors.append(f"{label}.members must be a non-empty array")
            members = []
        if any(not non_empty(member) for member in members):
            errors.append(f"{label}.members must contain strings only")
        else:
            if len(members) != len(set(members)):
                errors.append(f"{label}.members contains duplicates")
            for member in members:
                if member not in by_id:
                    errors.append(f"{label} references unknown repository: {member}")
        if not non_empty(family.get("target")):
            errors.append(f"{label}.target must be a non-empty string")
        if not non_empty(family.get("ownership_rule")):
            errors.append(f"{label}.ownership_rule must be a non-empty string")
        families[family_id] = family

    expected_families = {
        "hardware-workbench": {"pytyliki", "oplague"},
        "creative-media-studio": {"dind", "noi", "ventusample", "reaper"},
        "engineering-and-delivery": {"reaper", "builder-upt", "sam", "dak"},
        "combat-and-instruction": {"potreby", "kungen"},
        "mathematical-research": {"kaskad"},
    }
    for family_id, expected in expected_families.items():
        family = families.get(family_id)
        if family is None:
            errors.append(f"missing consolidation family: {family_id}")
            continue
        members = family.get("members", [])
        actual = set(members) if isinstance(members, list) and all(non_empty(x) for x in members) else set()
        if actual != expected:
            errors.append(f"{family_id} membership mismatch")
    combat = families.get("combat-and-instruction", {})
    combat_rule = str(combat.get("ownership_rule", "")).casefold()
    if not all(term in combat_rule for term in ("exactly eight planned slots", "hand", "foot", "guard")):
        errors.append("combat-and-instruction must preserve exactly eight Hand/Foot/Guard slots")

    raw_edges = portfolio.get("integrations")
    if not isinstance(raw_edges, list):
        errors.append("integrations must be an array")
        raw_edges = []
    for index, edge in enumerate(raw_edges):
        label = f"integrations[{index}]"
        if not isinstance(edge, dict):
            errors.append(f"{label} must be an object")
            continue
        source, target = edge.get("from"), edge.get("to")
        if not non_empty(source) or source not in by_id:
            errors.append(f"{label}.from references an unknown repository: {source}")
        if not non_empty(target) or (target not in by_id and target != "portfolio"):
            errors.append(f"{label}.to references an unknown repository: {target}")
        for field in ("capability", "status"):
            if not non_empty(edge.get(field)):
                errors.append(f"{label}.{field} must be a non-empty string")
        if not isinstance(edge.get("runtime_connected"), bool):
            errors.append(f"{label}.runtime_connected must be an explicit boolean")

    build = portfolio.get("shared_build_system")
    if not isinstance(build, dict):
        errors.append("shared_build_system must be an object")
    else:
        if build.get("expected_name") != "Build-Apt":
            errors.append("shared build-system identity must remain exactly Build-Apt")
        if not non_empty(build.get("status")):
            errors.append("shared_build_system.status must describe availability")
        if by_id.get("builder-upt", {}).get("repository") == "Ivan-VHS/Build-Apt":
            errors.append("Build-Apt and Builder-UPT must remain distinct")

    invariants = portfolio.get("invariants")
    if not isinstance(invariants, list) or not any(
        "VentuSample is the only audio/DSP owner" in str(value) for value in invariants
    ):
        errors.append("VentuSample must remain the sole audio/DSP owner")

    if fleet.get("schema_version") != 1:
        errors.append("fleet schema_version must be 1")
    if fleet.get("merge_method") != "squash":
        errors.append("fleet merge_method must remain squash")
    if not non_empty(fleet.get("automerge_label")):
        errors.append("fleet automerge_label must be a non-empty string")

    raw_fleet = fleet.get("repositories")
    if not isinstance(raw_fleet, list) or not raw_fleet:
        errors.append("fleet repositories must be a non-empty array")
        raw_fleet = []
    fleet_by_name: dict[str, dict[str, Any]] = {}
    for index, item in enumerate(raw_fleet):
        label = f"fleet.repositories[{index}]"
        if not isinstance(item, dict):
            errors.append(f"{label} must be an object")
            continue
        full_name = item.get("repo")
        if not non_empty(full_name):
            errors.append(f"{label}.repo must be a non-empty string")
            continue
        key = full_name.casefold()
        if key in fleet_by_name:
            errors.append(f"duplicate fleet repository: {full_name}")
        if key not in by_name:
            errors.append(f"fleet repository is absent from portfolio map: {full_name}")
        if not isinstance(item.get("enabled"), bool):
            errors.append(f"{label}.enabled must be a boolean")
        if item.get("task_dispatch_enabled") is not True:
            errors.append(f"{label}.task_dispatch_enabled must be true for every repository")
        branches = item.get("base_branches")
        if not isinstance(branches, list) or "main" not in branches:
            errors.append(f"{label}.base_branches must include main")
        fleet_by_name[key] = item

    for missing in sorted(set(by_name) - set(fleet_by_name)):
        errors.append(f"portfolio repository missing from fleet registry: {missing}")
    for stale in sorted(set(fleet_by_name) - set(by_name)):
        errors.append(f"stale fleet repository: {stale}")

    return errors


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Validate the unified portfolio capability map and SAM fleet registry."
    )
    parser.add_argument("--map", type=Path, default=DEFAULT_MAP)
    parser.add_argument("--fleet", type=Path, default=DEFAULT_FLEET)
    parser.add_argument("--format", choices=("text", "json"), default="text")
    args = parser.parse_args(argv)
    try:
        portfolio, fleet = load_json(args.map), load_json(args.fleet)
    except ValueError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2

    errors = validate(portfolio, fleet)
    repositories = portfolio.get("repositories", []) if isinstance(portfolio, dict) else []
    families = portfolio.get("consolidation_families", []) if isinstance(portfolio, dict) else []
    edges = portfolio.get("integrations", []) if isinstance(portfolio, dict) else []
    fleet_items = fleet.get("repositories", []) if isinstance(fleet, dict) else []
    enabled = sorted(
        item.get("repo", "") for item in fleet_items
        if isinstance(item, dict) and item.get("enabled") is True
    )
    deferred = sorted(
        item.get("repo", "") for item in fleet_items
        if isinstance(item, dict) and item.get("enabled") is False
    )
    report = {
        "status": "pass" if not errors else "fail",
        "summary": {
            "repositories": len(repositories) if isinstance(repositories, list) else 0,
            "families": len(families) if isinstance(families, list) else 0,
            "integration_edges": len(edges) if isinstance(edges, list) else 0,
            "runtime_connected_edges": sum(
                1 for edge in edges if isinstance(edge, dict) and edge.get("runtime_connected") is True
            ) if isinstance(edges, list) else 0,
            "auto_merge_enabled": len(enabled),
            "auto_merge_deferred": len(deferred),
            "errors": len(errors),
        },
        "deferred_repositories": deferred,
        "errors": errors,
    }
    if args.format == "json":
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        summary = report["summary"]
        print("SAM Portfolio Capability Fabric v1")
        print(
            f"Repositories: {summary['repositories']} | Families: {summary['families']} | "
            f"Integration edges: {summary['integration_edges']} | "
            f"Runtime-connected: {summary['runtime_connected_edges']}"
        )
        print(
            f"Auto-merge enabled: {summary['auto_merge_enabled']} | "
            f"Deferred pending qualification: {summary['auto_merge_deferred']}"
        )
        for name in deferred:
            print(f"DEFER  {name}")
        for error in errors:
            print(f"ERROR  {error}")
        print("RESULT: PASS" if not errors else "RESULT: FAIL")
    return 0 if not errors else 1


if __name__ == "__main__":
    raise SystemExit(main())
