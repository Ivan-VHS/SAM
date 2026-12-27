#!/usr/bin/env python3
"""Fail-closed validator for SAM's versioned ecosystem portfolio."""
from __future__ import annotations
import json
import re
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
REGISTRY = ".architecture/ecosystem-portfolio.v2.json"
DECLARATIONS = "nextgen-rollout-2026-12-19/ecosystem/registry.v1.json"
FLEET = ".github/federation-repos.json"
STATUSES = {"DECLARED", "IMPLEMENTED", "TESTED", "VERIFIED"}

def load(path):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"{path}: {exc}") from exc

def validate_data(portfolio, declarations, fleet):
    errors = []
    components = portfolio.get("components", [])
    ids = [c.get("id") for c in components]
    repos = [c.get("repository") for c in components]
    if len(ids) != len(set(ids)): errors.append("duplicate component id")
    if len(repos) != len(set(repos)): errors.append("duplicate repository")
    source = {p["id"]: p for p in declarations.get("projects", [])}
    actual = {c.get("id"): c for c in components}
    if set(source) != set(actual): errors.append("component set differs from declaration source")
    if portfolio.get("version_policy", {}).get("floating_versions") is not False:
        errors.append("floating contract versions must remain forbidden")
    contract_pattern = re.compile(r"^org\.ivanvhs\.[a-z0-9-]+/[1-9][0-9]*\.(0|[1-9][0-9]*)$")
    for component in components:
        for contract in component.get("provides", []) + component.get("consumes", []):
            if not isinstance(contract, str) or not contract_pattern.fullmatch(contract):
                errors.append(f"{component.get('id')}: contract must be an exact major.minor pin: {contract}")

    for cid, c in actual.items():
        p = source.get(cid)
        if not p: continue
        if sorted(c.get("provides", [])) != sorted(p.get("provides", [])):
            errors.append(f"{cid}: provides differs from source declaration")
        if sorted(c.get("consumes", [])) != sorted(p.get("consumes", [])):
            errors.append(f"{cid}: consumes differs from source declaration")
        identity = c.get("identity", {})
        if identity.get("state") == "PRESENT":
            if not identity.get("component_id") or not re.fullmatch(r"[0-9a-f]{40}", identity.get("source_blob_sha", "")):
                errors.append(f"{cid}: present passport must have component id and immutable blob SHA")
        if c.get("repository_access", {}).get("state") == "UNAVAILABLE":
            if identity.get("state") not in {"UNAVAILABLE", "MISSING"}:
                errors.append(f"{cid}: unavailable repository cannot claim a readable passport")
    expected = set()
    providers, consumers = {}, {}
    for c in components:
        for contract in c.get("provides", []):
            providers.setdefault(contract, []).append(c["id"])
        for contract in c.get("consumes", []):
            consumers.setdefault(contract, []).append(c["id"])
    for contract, producer_ids in providers.items():
        for producer in producer_ids:
            for consumer in consumers.get(contract, []):
                if producer != consumer:
                    expected.add((contract, producer, consumer))
    seen = []
    for flow in portfolio.get("flows", []):
        key = (flow.get("contract"), flow.get("producer"), flow.get("consumer"))
        seen.append(key)
        if key not in expected: errors.append(f"undeclared flow: {key}")
        status = flow.get("status")
        if status not in STATUSES: errors.append(f"invalid integration status: {status}")
        impl = flow.get("implementation_evidence") or []
        test = flow.get("test_evidence")
        verification = flow.get("verification_evidence")
        if status in {"IMPLEMENTED", "TESTED", "VERIFIED"}:
            if not impl or any(not x.get("path") or not re.fullmatch(r"[0-9a-f]{40}", x.get("blob_sha", "")) for x in impl):
                errors.append(f"{key}: implementation status requires path and blob SHA")
        if status in {"TESTED", "VERIFIED"}:
            if not isinstance(test, dict) or test.get("result") != "PASS" or not test.get("command") or not re.fullmatch(r"[0-9a-f]{40}", test.get("head_sha", "")):
                errors.append(f"{key}: tested status requires PASS, command and exact head SHA")
        if status == "VERIFIED":
            if not isinstance(verification, dict) or verification.get("conclusion") != "success" or not verification.get("run_url") or not re.fullmatch(r"[0-9a-f]{64}", verification.get("artifact_sha256", "")) or verification.get("head_sha") != test.get("head_sha"):
                errors.append(f"{key}: verified status requires successful CI and matching artifact/head evidence")
        if status in {"IMPLEMENTED", "TESTED", "VERIFIED"}:
            for cid in key[1:]:
                if actual.get(cid, {}).get("repository_access", {}).get("state") != "AVAILABLE":
                    errors.append(f"{key}: unavailable endpoint cannot be promoted beyond DECLARED")
    if len(seen) != len(set(seen)): errors.append("duplicate producer-consumer flow")
    if set(seen) != expected: errors.append("producer-consumer graph is incomplete")
    contract_rows = {c["id"]: c for c in portfolio.get("contracts", [])}
    if set(contract_rows) != set(providers) | set(consumers): errors.append("contract catalogue differs from component declarations")
    for contract in set(providers) | set(consumers):
        row = contract_rows.get(contract, {})
        if sorted(row.get("providers", [])) != sorted(providers.get(contract, [])) or sorted(row.get("consumers", [])) != sorted(consumers.get(contract, [])):
            errors.append(f"{contract}: contract catalogue endpoint mismatch")
    fleet_rows = fleet.get("repositories", [])
    fleet_map = {r.get("repo"): r for r in fleet_rows}
    if len(fleet_map) != len(fleet_rows): errors.append("duplicate fleet allow-list entry")
    for c in components:
        row = fleet_map.get(c.get("repository"))
        available = c.get("repository_access", {}).get("state") == "AVAILABLE"
        if row is None: errors.append(f"{c.get('repository')}: missing from fleet allow-list")
        elif bool(row.get("enabled")) != available:
            errors.append(f"{c.get('repository')}: enabled state must match observed availability")
        elif row.get("availability") != c.get("repository_access", {}).get("state"):
            errors.append(f"{c.get('repository')}: fleet availability drift")
    return errors

def validate_repository(root=ROOT):
    portfolio = load(root / REGISTRY)
    declarations = load(root / DECLARATIONS)
    fleet = load(root / FLEET)
    errors = validate_data(portfolio, declarations, fleet)
    passport = load(root / ".ecosystem/component.json")
    if passport.get("component_id") != "sam.merge-control-plane" or passport.get("repository") != "Ivan-VHS/SAM":
        errors.append("SAM machine passport identity mismatch")
    if passport.get("contract_file") != REGISTRY: errors.append("SAM passport contract_file mismatch")
    return errors

def main():
    try:
        errors = validate_repository()
    except ValueError as exc:
        print(f"PORTFOLIO_INVALID: {exc}", file=sys.stderr)
        return 2
    if errors:
        for error in errors: print(f"ERROR: {error}", file=sys.stderr)
        print("ECOSYSTEM_PORTFOLIO_V2:FAIL")
        return 1
    print("ECOSYSTEM_PORTFOLIO_V2:PASS")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
