"""Application-facing Actuator read models shared by CLI and Control Center."""
from __future__ import annotations
import os
from pathlib import Path
from typing import Any
from .ledger import read_events, verify_event_ledger
from .policy import load_toml, probe_architectural_conformance

MODULES = (
    {"id": "execution-context", "name": "Execution context forge", "state": "IMPLEMENTED", "detail": "Immutable, digest-sealed webhook context."},
    {"id": "artifact-chain", "name": "Artifact integrity chain", "state": "IMPLEMENTED", "detail": "SHA-256 content digest and HMAC-SHA256 sidecar seals."},
    {"id": "architecture-probe", "name": "Architecture conformance", "state": "IMPLEMENTED", "detail": "TOML rules, dependency extraction and blocker reports."},
    {"id": "merge-adjudicator", "name": "Merge readiness adjudicator", "state": "IMPLEMENTED", "detail": "Pure fail-closed decision over required evidence gates."},
    {"id": "event-ledger", "name": "Append-only event ledger", "state": "IMPLEMENTED", "detail": "SHA-256 hash chain with integrity verification."},
    {"id": "impact-graph", "name": "Change impact planner", "state": "IMPLEMENTED", "detail": "Deterministic targeted plan with mandatory sanity and seal stages."},
    {"id": "github-write-adapter", "name": "GitHub write adapter", "state": "DELEGATED", "detail": "Existing fleet auto-merge adapter remains the only approved remote write path."},
    {"id": "live-evidence", "name": "Live GitHub evidence intake", "state": "NEXT_ADAPTER", "detail": "Requires authenticated, freshness-aware check, review and rules snapshots."},
    {"id": "deterministic-build", "name": "Reproducible build verifier", "state": "NEXT_ADAPTER", "detail": "Two isolated hosts and binary comparison are not claimed as active yet."},
    {"id": "supply-chain", "name": "Supply-chain and provenance probes", "state": "NEXT_ADAPTER", "detail": "SBOM, provenance and runner isolation adapters are not claimed as active yet."},
)

def build_overview(root: str | Path) -> dict[str, Any]:
    repo = Path(root).resolve()
    config = load_toml(repo / ".actuator" / "config.toml")
    architecture = probe_architectural_conformance(repo)
    ledger_path = repo / ".actuator" / "state" / "events.jsonl"
    ledger = verify_event_ledger(ledger_path)
    events = read_events(ledger_path, limit=8)
    architecture_value = architecture.value if architecture.ok else {
        "valid": False, "rule_count": 0, "source_file_count": 0, "violation_count": 1,
        "violations": [{"rule": architecture.code, "file": "", "dependency": architecture.details, "severity": "BLOCKER"}],
    }
    ledger_value = ledger.value if ledger.ok else {
        "valid": False, "count": 0, "head_hash": None, "error": ledger.code, "details": ledger.details,
    }
    event_items = events.value if events.ok and events.value else []
    ready = bool(config.ok and architecture.ok and architecture_value["valid"] and ledger.ok)
    app = config.value.get("application", {}) if config.ok else {}
    execution = config.value.get("execution", {}) if config.ok else {}
    return {
        "schema": "sam.actuator.overview.v1", "application": app.get("name", "SAM"),
        "module": app.get("module", "GitHub Actuator"), "spec_version": app.get("spec_version", "1.0.0"),
        "state": "OPERATIONAL" if ready else "ATTENTION_REQUIRED", "mode": "LOCAL_READ_ONLY",
        "remote_write_enabled": False,
        "signing_key_configured": len(os.environ.get("SAM_ACTUATOR_SIGNING_KEY", "").encode("utf-8")) >= 32,
        "config_valid": config.ok, "architecture": architecture_value, "ledger": ledger_value,
        "execution": {"timeout_minutes": execution.get("timeout_minutes", 60),
                      "max_parallel_jobs": execution.get("max_parallel_jobs", 4),
                      "always_run_sanity": execution.get("always_run_sanity", True),
                      "always_seal_artifacts": execution.get("always_seal_artifacts", True)},
        "modules": list(MODULES), "recent_events": event_items,
    }
