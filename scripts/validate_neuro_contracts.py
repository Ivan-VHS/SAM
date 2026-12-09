#!/usr/bin/env python3
"""Validate SAM neuro contracts, source provenance and supervised profiles."""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator

ROOT = Path(__file__).resolve().parents[1]
SOURCE_DIGEST = re.compile(r"^(?:[0-9a-f]{40}|[0-9a-f]{64})$")
SHA64 = re.compile(r"^[0-9a-f]{64}$")


def load_json(relative: str) -> Any:
    path = ROOT / relative
    if not path.is_file():
        raise ValueError(f"missing JSON file: {relative}")
    with path.open("r", encoding="utf-8") as stream:
        return json.load(stream)


def validate_schema(instance_path: str, schema_path: str) -> None:
    schema = load_json(schema_path)
    instance = load_json(instance_path)
    Draft202012Validator.check_schema(schema)
    validator = Draft202012Validator(schema)
    errors = sorted(validator.iter_errors(instance), key=lambda error: "/".join(str(item) for item in error.absolute_path))
    if errors:
        error = errors[0]
        location = "/".join(str(item) for item in error.absolute_path) or "<root>"
        raise ValueError(f"{instance_path}: {location}: {error.message}")


def validate_gui_profile(path: str) -> None:
    profile = load_json(path)
    if profile.get("schema") != "dak.gui-neuro-profile.v1" or profile.get("version") != 1:
        raise ValueError(f"{path}: unsupported schema/version")
    if not isinstance(profile.get("ui_stack"), list) or not profile["ui_stack"]:
        raise ValueError(f"{path}: ui_stack must be non-empty")
    if not isinstance(profile.get("primary_ui_surfaces"), list) or not profile["primary_ui_surfaces"]:
        raise ValueError(f"{path}: primary_ui_surfaces must be non-empty")

    automation = profile.get("automation", {})
    required_automation = {
        "agent_mode": "supervised-neuro-agent",
        "target_branch_policy": "feature-branch-only",
        "human_review_required": True,
        "allow_main_branch_writes": False,
        "allow_auto_merge": False,
    }
    for key, expected in required_automation.items():
        if automation.get(key) != expected:
            raise ValueError(f"{path}: automation.{key} must be {expected!r}")
    if "not invoked by this workflow" not in str(automation.get("model_runtime", "")):
        raise ValueError(f"{path}: profile must not claim an unconfigured model runtime")

    privacy = profile.get("privacy", {})
    privacy_expected = {
        "external_model_data": "deny_by_default",
        "telemetry": "disabled",
        "secret_access": "deny",
    }
    for key, expected in privacy_expected.items():
        if privacy.get(key) != expected:
            raise ValueError(f"{path}: privacy.{key} must be {expected!r}")

    for key in ("allowed_write_paths", "protected_write_paths"):
        rules = profile.get(key)
        if not isinstance(rules, list) or not rules:
            raise ValueError(f"{path}: {key} must be non-empty")
        for rule in rules:
            if not isinstance(rule, str) or not rule or rule.startswith("/") or ".." in rule or "\\" in rule:
                raise ValueError(f"{path}: unsafe {key} entry {rule!r}")


def validate_memory_and_cognitive_contracts() -> None:
    memory = load_json("neuro/contracts/memory-ledger.v1.json")
    if memory.get("storage_mode") != "local_only":
        raise ValueError("memory ledger must remain local-only")
    if memory.get("consent", {}).get("required") is not True:
        raise ValueError("memory ledger must require explicit consent")
    if memory.get("consent", {}).get("receipt_verification") != "trusted_local_consent_adapter":
        raise ValueError("memory ledger must require trusted consent receipt verification")
    if memory.get("deletion", {}).get("ledger_claims_physical_erasure") is not False:
        raise ValueError("memory ledger must not claim unconfirmed physical erasure")
    if memory.get("store_raw_content_in_ledger") is not False:
        raise ValueError("memory ledger must not store raw payload content")

    cognition = load_json("neuro/contracts/cognitive-operations.v1.json")
    if cognition.get("cognitive_claims", {}).get("human_consciousness_claim") is not False:
        raise ValueError("cognitive contract must not make consciousness claims")
    if cognition.get("formal_status", {}).get("model_score_is_not_proof") is not True:
        raise ValueError("cognitive contract must distinguish scores from formal proofs")
    if cognition.get("history", {}).get("revision_is_append_only") is not True:
        raise ValueError("cognitive revisions must preserve history")


def validate_upstream_manifest() -> int:
    manifest = load_json("neuro/UPSTREAM_MANIFEST.json")
    if manifest.get("schema") != "sam.neuro.upstream-manifest.v1":
        raise ValueError("unsupported upstream manifest schema")
    entries = manifest.get("entries")
    if not isinstance(entries, list) or not entries:
        raise ValueError("upstream manifest must contain entries")

    seen_destinations: set[str] = set()
    for entry in entries:
        source_repo = entry.get("source_repository")
        source_path = entry.get("source_path")
        source_sha = entry.get("source_digest")
        target = entry.get("sam_path")
        if not source_repo or not source_path or not SOURCE_DIGEST.fullmatch(str(source_sha or "")):
            raise ValueError(f"invalid upstream source identity: {entry!r}")
        if target == "not_copied":
            continue
        if not isinstance(target, str) or target in seen_destinations:
            raise ValueError(f"duplicate or invalid SAM destination: {target!r}")
        seen_destinations.add(target)
        if not (ROOT / target).is_file():
            raise ValueError(f"manifest destination does not exist: {target}")

    if not any(entry.get("license_status") == "no_general_license" for entry in entries):
        raise ValueError("DAK's no-general-license boundary must remain explicit")
    if not any(entry.get("license_status") == "MIT" for entry in entries):
        raise ValueError("MIT source license provenance is missing")
    if not any(entry.get("license_status") == "Apache-2.0" for entry in entries):
        raise ValueError("Apache-2.0 source license provenance is missing")
    return len(entries)


def main() -> int:
    checks = [
        ("neuro/catalog/neural-system-catalog.v1.json", "neuro/schemas/neural-system-contract.v1.schema.json"),
        ("neuro/contracts/dak-neural-system-contract.v1.json", "neuro/schemas/neural-system-contract.v1.schema.json"),
        ("neuro/contracts/reaper-neural-system-contract.v1.json", "neuro/schemas/neural-system-contract.v1.schema.json"),
        ("neuro/contracts/pytyliki-neural-system-contract.v1.json", "neuro/schemas/neural-system-contract.v1.schema.json"),
        ("neuro/contracts/reaper-neural-contract.v1.json", "neuro/schemas/neural-contract.v1.schema.json"),
        ("neuro/contracts/pytyliki-neuro-suite.v1.json", "neuro/schemas/neuro-suite.v1.schema.json"),
    ]
    for instance, schema in checks:
        validate_schema(instance, schema)

    for path in (
        "neuro/contracts/dak-gui-neuro-profile.v1.json",
        "neuro/contracts/reaper-gui-neuro-profile.v1.json",
    ):
        validate_gui_profile(path)

    validate_memory_and_cognitive_contracts()
    entries = validate_upstream_manifest()
    print(f"SAM_NEURO_CONTRACTS:PASS ({len(checks)} JSON schemas, 2 supervised profiles, {entries} provenance entries)")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as error:  # CI reports one precise contract failure.
        print(f"SAM_NEURO_CONTRACTS:FAIL: {error}", file=sys.stderr)
        raise SystemExit(1)
