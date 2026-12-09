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


def validate_neuroc_policy_source() -> None:
    common_path = ROOT / "neuro/reaper/frameworks/banka/common.rpr"
    neuroc_path = ROOT / "neuro/reaper/frameworks/banka/languages/neuroc.rpr"
    common = common_path.read_text(encoding="utf-8")
    neuroc = neuroc_path.read_text(encoding="utf-8")
    required_common = (
        '"neural.write"', '"neural.stimulate"', '"memory.overwrite"',
        '"identity.mutate"', '"network.remote-control"',
        'request[5] != "inspect"', 'request[5] != "plan"', 'request[5] != "simulate"',
        '"no-execution"', '"no-host-dispatch"', '"no-physical-side-effects"',
    )
    for token in required_common:
        if token not in common:
            raise ValueError(f"BANKA common policy lost hard-deny token: {token}")
    required_neuroc = (
        '"banka.neuroc.v1"', '"reference-runtime-only"', '"plan-only-no-host-dispatch"',
        '"banka.neuroc.dataset-metadata.v1"', '"neural.write", "denied"',
        '"neural_stimulation"', '"synaptic_injection"', '"motor_pattern_write"',
        '"pseudonymous-or-asset-references-only"', '"evidence-required"',
    )
    for token in required_neuroc:
        if token not in neuroc:
            raise ValueError(f"NeuroC read-only contract lost safety token: {token}")
    if "neural.write" in neuroc.split("export craft blocked_operations() {", 1)[0].split("export craft capability_allowlist() {", 1)[-1].split("}", 1)[0]:
        raise ValueError("NeuroC capability allow-list must not grant neural writes")


def validate_kaskad_research_assets() -> int:
    catalogue = load_json("neuro/kaskad/K3_25_EXTENDED_MODELS.v1.json")
    if catalogue.get("catalogue_id") != "K3-ETM-25":
        raise ValueError("unsupported K3 extended-model catalogue")
    if catalogue.get("registry_role") != "research_model_catalogue_not_theorem_registry":
        raise ValueError("K3-ETM-25 must remain a research catalogue, not a theorem registry")
    base = catalogue.get("base", {})
    if base.get("radix") != 1000 or base.get("canonical_core_mutated") is not False:
        raise ValueError("K3 canonical radix/core invariants changed")
    if catalogue.get("execution_policy", {}).get("base_invariants_immutable") is not True:
        raise ValueError("K3 base invariants must remain immutable")

    categories = catalogue.get("categories")
    if not isinstance(categories, list) or len(categories) != 5:
        raise ValueError("K3-ETM-25 must contain five model categories")
    models = [item for category in categories for item in category.get("entries", [])]
    if len(models) != 25:
        raise ValueError("K3-ETM-25 must contain exactly 25 research model entries")
    for model in models:
        status = model.get("status_record", {})
        if status.get("proof_status") != "not_proved":
            raise ValueError(f"{model.get('id')}: model proof status must remain not_proved")
        if status.get("implementation_status") != "not_implemented":
            raise ValueError(f"{model.get('id')}: model implementation status must remain not_implemented")
        if status.get("independent_review_status") != "not_reviewed":
            raise ValueError(f"{model.get('id')}: model review status must remain not_reviewed")
        if not model.get("formal_contract", {}).get("open_obligation"):
            raise ValueError(f"{model.get('id')}: proof obligations are required")

    vectors = load_json("neuro/kaskad/K3_REFERENCE_VECTORS.json")
    if vectors.get("theory") != "K3" or vectors.get("radix") != 1000:
        raise ValueError("K3 reference vector identity is invalid")
    if not vectors.get("vectors"):
        raise ValueError("K3 reference vector set must be non-empty")
    for vector in vectors["vectors"]:
        if vector.get("status") != "reference_expected_not_execution_pass":
            raise ValueError(f"{vector.get('id')}: reference vectors must not be represented as executed passes")

    legacy_vectors = load_json("neuro/kaskad/k3-vectors.json")
    if legacy_vectors.get("format") != "K3-CONFORMANCE" or legacy_vectors.get("version") != 1:
        raise ValueError("K3 legacy conformance corpus identity is invalid")
    if not legacy_vectors.get("canonical") or not legacy_vectors.get("invalid_words"):
        raise ValueError("K3 conformance corpus is incomplete")

    resilience = load_json("neuro/kaskad/hc-crg-resilience-model.v1.json")
    if resilience.get("scope") != "facility_service_availability":
        raise ValueError("HC-CRG resilience model scope changed")
    if "does not model biological viability" not in resilience.get("evidence_boundary", ""):
        raise ValueError("HC-CRG model must retain its explicit facility-only boundary")
    parameters = resilience.get("parameters", {})
    q = parameters.get("q_common_cause_failure_probability")
    nodes = parameters.get("nodes", [])
    if not isinstance(q, (int, float)) or not 0 <= q <= 1 or not nodes:
        raise ValueError("HC-CRG probability parameters are invalid")
    product = 1.0
    for node in nodes:
        probability = node.get("p_local_failure_given_no_common_cause")
        if not isinstance(probability, (int, float)) or not 0 <= probability <= 1:
            raise ValueError("HC-CRG local failure probability is invalid")
        product *= probability
    computed = (1.0 - q) * (1.0 - product)
    expected = resilience.get("worked_example", {}).get("availability_fraction")
    if not isinstance(expected, (int, float)) or abs(computed - expected) > 1e-9:
        raise ValueError("HC-CRG finite arithmetic example does not match its stated equation")
    return len(models)


def validate_k3_114_stage_assets() -> int:
    plan = load_json("neuro/kaskad/K3_25_EXTENDED_MODELS_114_STAGE_PLAN.v1.json")
    status = load_json("neuro/kaskad/K3_25_EXTENDED_MODELS_114_STAGE_STATUS.v1.json")
    if plan.get("plan_id") != "K3-ETM-114" or status.get("plan_id") != "K3-ETM-114":
        raise ValueError("unsupported K3-ETM-114 plan/status identity")
    if plan.get("catalogue_id") != "K3-ETM-25" or status.get("catalogue_id") != "K3-ETM-25":
        raise ValueError("K3-ETM-114 must remain scoped to K3-ETM-25")
    if (plan.get("stage_count"), plan.get("workstream_count"), plan.get("models_count"),
        plan.get("total_model_stage_cells")) != (114, 19, 25, 2850):
        raise ValueError("K3-ETM-114 plan dimensions changed unexpectedly")
    stages = plan.get("stages", [])
    planned_models = plan.get("model_progress", [])
    status_models = status.get("model_progress", [])
    if len(stages) != 114 or len(planned_models) != 25 or len(status_models) != 25:
        raise ValueError("K3-ETM-114 must include 114 stages and 25 model records")
    if [stage.get("ordinal") for stage in stages] != list(range(1, 115)):
        raise ValueError("K3-ETM-114 stage ordinals must be contiguous")
    if len({stage.get("stage_id") for stage in stages}) != 114:
        raise ValueError("K3-ETM-114 stage IDs must be unique")

    planned_by_model = {item.get("model_id"): item for item in planned_models}
    status_by_model = {item.get("model_id"): item for item in status_models}
    if len(planned_by_model) != 25 or set(planned_by_model) != set(status_by_model):
        raise ValueError("K3-ETM-114 plan and status model identities differ")

    completed = pending_review = not_started = 0
    for model_id, planned in planned_by_model.items():
        observed = status_by_model[model_id]
        for item in (planned, observed):
            if item.get("proof_status") != "not_proved":
                raise ValueError(f"{model_id}: proof status must remain not_proved")
            if item.get("implementation_status") != "not_implemented":
                raise ValueError(f"{model_id}: implementation status must remain not_implemented")
            if item.get("independent_review_status") != "not_reviewed":
                raise ValueError(f"{model_id}: independent review must remain not_reviewed")
        if planned != observed:
            raise ValueError(f"{model_id}: current status snapshot differs from the pinned plan progress record")
        done = planned.get("completed_stage_ids", [])
        captured = planned.get("captured_pending_review_stage_ids", [])
        remaining = planned.get("not_started_stage_range", [])
        if done != list(range(1, 7)) or captured != list(range(7, 13)) or remaining != [13, 114]:
            raise ValueError(f"{model_id}: unexpected K3-ETM-114 progress or review boundary")
        completed += len(done)
        pending_review += len(captured)
        not_started += remaining[1] - remaining[0] + 1

    summary = status.get("completion_summary", {})
    expected = {
        "models": 25,
        "stages_per_model": 114,
        "total_model_stage_cells": 2850,
        "completed_cells": 150,
        "captured_pending_review_cells": 150,
        "not_started_cells": 2550,
        "proven_models": 0,
        "implemented_models": 0,
        "independently_reviewed_models": 0,
    }
    calculated = {
        "models": len(planned_by_model),
        "stages_per_model": len(stages),
        "total_model_stage_cells": len(planned_by_model) * len(stages),
        "completed_cells": completed,
        "captured_pending_review_cells": pending_review,
        "not_started_cells": not_started,
        "proven_models": 0,
        "implemented_models": 0,
        "independently_reviewed_models": 0,
    }
    for key, value in expected.items():
        if summary.get(key) != value or calculated[key] != value:
            raise ValueError(f"K3-ETM-114 summary mismatch for {key}")
    expected_fraction = completed / (len(stages) * len(planned_by_model))
    if abs(float(summary.get("completed_fraction", -1)) - expected_fraction) > 1e-12:
        raise ValueError("K3-ETM-114 completion fraction does not match the stage records")

    vector_suite = load_json("neuro/kaskad/k3-25-extended-models.v1.json")
    if vector_suite.get("status") != "fixtures_defined_domain_execution_pending":
        raise ValueError("K3-ETM conformance fixtures must remain pending execution")
    tests = vector_suite.get("tests", [])
    if len(tests) != 25:
        raise ValueError("K3-ETM conformance suite must retain 25 model-scoped fixtures")
    for fixture in tests:
        if fixture.get("verification_status") != "fixture_defined_execution_not_claimed":
            raise ValueError(f"{fixture.get('test_id')}: fixture maturity must remain explicit")
    return len(stages) * len(planned_by_model)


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
        ("neuro/kaskad/K3_25_EXTENDED_MODELS.v1.json", "neuro/kaskad/schemas/k3-25-extended-models.v1.schema.json"),
        ("neuro/kaskad/K3_REFERENCE_VECTORS.json", "neuro/kaskad/schemas/k3-reference-vectors.v1.schema.json"),
        ("neuro/kaskad/K3_25_EXTENDED_MODELS_114_STAGE_PLAN.v1.json", "neuro/kaskad/schemas/k3-25-extended-models-114-stage.v1.schema.json"),
        ("neuro/kaskad/K3_25_EXTENDED_MODELS_114_STAGE_STATUS.v1.json", "neuro/kaskad/schemas/k3-25-extended-models-114-stage-status.v1.schema.json"),
        ("neuro/kaskad/k3-25-extended-models.v1.json", "neuro/kaskad/schemas/k3-25-extended-model-conformance.v1.schema.json"),
    ]
    for instance, schema in checks:
        validate_schema(instance, schema)

    for path in (
        "neuro/contracts/dak-gui-neuro-profile.v1.json",
        "neuro/contracts/reaper-gui-neuro-profile.v1.json",
    ):
        validate_gui_profile(path)

    validate_memory_and_cognitive_contracts()
    validate_neuroc_policy_source()
    k3_models = validate_kaskad_research_assets()
    k3_stage_cells = validate_k3_114_stage_assets()
    entries = validate_upstream_manifest()
    print(f"SAM_NEURO_CONTRACTS:PASS ({len(checks)} JSON schemas, {k3_models} K3 research models, {k3_stage_cells} K3 stage cells, 2 supervised profiles, {entries} provenance entries)")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as error:  # CI reports one precise contract failure.
        print(f"SAM_NEURO_CONTRACTS:FAIL: {error}", file=sys.stderr)
        raise SystemExit(1)
