#!/usr/bin/env python3
"""Validate SAM's staged rollout contract and the live fleet allow-list format."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any


def read_json(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"{path}: {exc}") from exc
    if not isinstance(value, dict):
        raise ValueError(f"{path}: top-level JSON value must be an object")
    return value


def validate_data(contract: dict[str, Any], fleet: dict[str, Any]) -> list[str]:
    errors: list[str] = []

    if contract.get("schema") != "sam.ecosystem-rollout.v1":
        errors.append("contract schema must be sam.ecosystem-rollout.v1")
    if contract.get("version") != 1:
        errors.append("contract version must be 1")
    if contract.get("fleet_source") != ".github/federation-repos.json":
        errors.append("fleet_source must point to the canonical federation allow-list")
    if contract.get("default_branch") != "main":
        errors.append("default_branch must be main")

    task = contract.get("task_envelope")
    required_task_fields = {
        "task_id", "repository", "base_sha", "scope", "constraints",
        "acceptance_tests", "dependencies", "risk", "budget",
    }
    if not isinstance(task, dict):
        errors.append("task_envelope must be an object")
    else:
        fields = task.get("required_fields")
        if not isinstance(fields, list) or set(fields) != required_task_fields:
            errors.append("task_envelope.required_fields must contain the exact required field set")
        if task.get("base_sha_length") != 40:
            errors.append("task_envelope.base_sha_length must be 40")

    commit = contract.get("commit_policy")
    required_true = {
        "feature_branch_required", "one_repository_per_branch",
        "small_reviewable_commits", "conventional_commits",
        "exact_head_sha_ci_required", "stale_head_invalidates_prior_ci",
        "auto_merge_request_only",
    }
    required_false = {"direct_default_branch_writes", "force_push", "history_rewrite"}
    if not isinstance(commit, dict):
        errors.append("commit_policy must be an object")
    else:
        for key in required_true:
            if commit.get(key) is not True:
                errors.append(f"commit_policy.{key} must be true")
        for key in required_false:
            if commit.get(key) is not False:
                errors.append(f"commit_policy.{key} must be false")

    gate = contract.get("pull_request_gate")
    if not isinstance(gate, dict):
        errors.append("pull_request_gate must be an object")
    else:
        for key in (
            "require_open", "reject_draft", "require_allowlisted_repository",
            "required_checks_must_be_present", "required_checks_must_succeed",
            "require_resolved_threads", "require_conventional_title",
            "require_dependency_satisfaction", "allow_auto_merge_request",
        ):
            if gate.get(key) is not True:
                errors.append(f"pull_request_gate.{key} must be true")
        if not isinstance(gate.get("minimum_human_approvals"), int) or gate["minimum_human_approvals"] < 1:
            errors.append("pull_request_gate.minimum_human_approvals must be at least 1")
        conclusions = gate.get("fail_closed_conclusions")
        if not isinstance(conclusions, list) or not {"failure", "cancelled", "skipped", "missing", "unknown"}.issubset(set(conclusions)):
            errors.append("pull_request_gate.fail_closed_conclusions is missing fail-closed states")

    integration = contract.get("integration_sequence")
    if not isinstance(integration, list) or len(integration) < 7:
        errors.append("integration_sequence must define the full producer-first sequence")
    else:
        joined = " ".join(str(item) for item in integration)
        ordered_tokens = (
            "contract-owner", "producer-implements", "producer-pins",
            "consumer-adapters", "producer-consumer-conformance",
            "fleet-compatibility", "legacy-path-retired",
        )
        positions = [joined.find(token) for token in ordered_tokens]
        if any(position < 0 for position in positions) or positions != sorted(positions):
            errors.append("integration_sequence must be contract -> producer -> consumers -> conformance -> retirement")

    rings = contract.get("rollout_rings")
    expected_rings = ["canary", "limited", "broad", "stable"]
    if not isinstance(rings, list):
        errors.append("rollout_rings must be an array")
    else:
        ids = [item.get("id") for item in rings if isinstance(item, dict)]
        orders = [item.get("order") for item in rings if isinstance(item, dict)]
        if ids != expected_rings or orders != [1, 2, 3, 4]:
            errors.append("rollout_rings must be ordered canary, limited, broad, stable")
        if len(rings) != 4 or any(
            not isinstance(item, dict)
            or not isinstance(item.get("promotion_requires"), list)
            or not item["promotion_requires"]
            for item in rings
        ):
            errors.append("each rollout ring must declare at least one promotion requirement")

    rollback = contract.get("rollback")
    if not isinstance(rollback, dict):
        errors.append("rollback must be an object")
    else:
        for key in (
            "required", "preserve_last_known_good",
            "preserve_failed_attempt_receipt",
            "never_silently_downgrade_user_data",
            "unknown_restore_safety_requires_operator",
        ):
            if rollback.get(key) is not True:
                errors.append(f"rollback.{key} must be true")
        if not isinstance(rollback.get("migration_strategies"), list) or len(rollback["migration_strategies"]) < 3:
            errors.append("rollback must define at least three safe migration strategies")

    if not isinstance(contract.get("stop_conditions"), list) or len(contract["stop_conditions"]) < 5:
        errors.append("stop_conditions must include critical rollout failure conditions")
    if not isinstance(contract.get("receipt_fields"), list) or len(contract["receipt_fields"]) < 15:
        errors.append("receipt_fields must preserve task, SHA, CI, artifact and rollout provenance")
    if not isinstance(contract.get("forbidden_actions"), list) or len(contract["forbidden_actions"]) < 8:
        errors.append("forbidden_actions must cover unsafe GitHub and deployment side effects")

    repos = fleet.get("repositories")
    if not isinstance(repos, list) or not repos:
        errors.append("fleet allow-list must contain a non-empty repositories array")
    else:
        names: list[str] = []
        for index, repo in enumerate(repos):
            if not isinstance(repo, dict):
                errors.append(f"fleet repository entry {index} must be an object")
                continue
            name = repo.get("repo")
            if not isinstance(name, str) or not name.startswith("Ivan-VHS/"):
                errors.append(f"fleet repository entry {index} has an invalid repository name")
                continue
            names.append(name)
            if repo.get("enabled") is not True:
                errors.append(f"fleet repository {name} must be explicitly enabled")
            branches = repo.get("base_branches")
            if not isinstance(branches, list) or "main" not in branches:
                errors.append(f"fleet repository {name} must include main as its base branch")
        if len(names) != len(set(names)):
            errors.append("fleet allow-list contains duplicate repository entries")

    schema = contract.get("$schema")
    if not isinstance(schema, str) or not schema:
        errors.append("contract must declare its JSON Schema reference")

    return errors


def validate_repository(root: Path) -> list[str]:
    contract_path = root / "contracts" / "ecosystem_rollout.v1.json"
    schema_path = root / "contracts" / "ecosystem_rollout.v1.schema.json"
    fleet_path = root / ".github" / "federation-repos.json"

    try:
        contract = read_json(contract_path)
        fleet = read_json(fleet_path)
        schema = read_json(schema_path)
    except ValueError as exc:
        return [str(exc)]

    errors = validate_data(contract, fleet)
    if schema.get("$schema") != "https://json-schema.org/draft/2020-12/schema":
        errors.append("schema must use JSON Schema draft 2020-12")
    if schema.get("properties", {}).get("schema", {}).get("const") != "sam.ecosystem-rollout.v1":
        errors.append("schema identity does not match the rollout contract")
    if schema.get("additionalProperties") is not False:
        errors.append("schema must reject undeclared top-level properties")
    return errors


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo-root", type=Path, default=Path.cwd())
    args = parser.parse_args()
    errors = validate_repository(args.repo_root.resolve())
    if errors:
        for error in errors:
            print(f"ERROR: {error}", file=sys.stderr)
        return 1
    print("Ecosystem staged rollout contract: valid")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
