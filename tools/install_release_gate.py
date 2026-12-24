#!/usr/bin/env python3
"""Fail-closed release evidence gate for installer-ready application bundles.

This gate produces a decision receipt only. It does not publish artifacts,
change GitHub settings, request auto-merge, or install software.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path
from typing import Any

SCHEMA = "sam.install-release-evidence.v1"
_SHA256 = re.compile(r"^[0-9a-f]{64}$")
_CHECKS = ("build", "install_smoke", "checksum", "signature", "provenance")


class GateError(ValueError):
    """Malformed release evidence."""


def _canonical(value: Any) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False, allow_nan=False).encode("utf-8")


def evaluate_evidence(data: Any) -> dict[str, Any]:
    fields = {"schema", "repository", "version", "channel", "artifact",
              "checks", "review_approvals", "mirror_readbacks", "rollback_target"}
    if not isinstance(data, dict) or set(data) != fields:
        raise GateError(f"evidence fields must be exactly {sorted(fields)}")
    if data["schema"] != SCHEMA:
        raise GateError(f"schema must be {SCHEMA}")
    if not isinstance(data["channel"], str) or data["channel"] not in {"nightly", "beta", "stable"}:
        raise GateError("unsupported release channel")
    if not isinstance(data["repository"], str) or not re.fullmatch(
            r"Ivan-VHS/[A-Za-z0-9_.-]+", data["repository"]):
        raise GateError("repository must be an Ivan-VHS repository")
    if not isinstance(data["version"], str) or not data["version"].strip():
        raise GateError("version must be non-empty text")
    artifact = data["artifact"]
    if not isinstance(artifact, dict) or set(artifact) != {"name", "size_bytes", "sha256"}:
        raise GateError("artifact must contain name, size_bytes and sha256")
    if not isinstance(artifact["name"], str) or not artifact["name"].strip():
        raise GateError("artifact name must be non-empty")
    if (not isinstance(artifact["size_bytes"], int) or isinstance(artifact["size_bytes"], bool)
            or artifact["size_bytes"] <= 0):
        raise GateError("artifact size_bytes must be a positive integer")
    if not isinstance(artifact["sha256"], str) or not _SHA256.fullmatch(artifact["sha256"]):
        raise GateError("artifact sha256 must be lowercase hexadecimal")
    checks = data["checks"]
    if not isinstance(checks, dict) or set(checks) != set(_CHECKS):
        raise GateError(f"checks must contain exactly {list(_CHECKS)}")
    for name, status in checks.items():
        if not isinstance(status, str) or status not in {"passed", "failed", "unknown"}:
            raise GateError(f"unsupported check status for {name}")
    for field in ("review_approvals", "mirror_readbacks"):
        if not isinstance(data[field], int) or isinstance(data[field], bool) or data[field] < 0:
            raise GateError(f"{field} must be a non-negative integer")
    if data["rollback_target"] is not None and (
            not isinstance(data["rollback_target"], str) or not data["rollback_target"].strip()):
        raise GateError("rollback_target must be non-empty text or null")

    reasons: list[str] = []
    for name in _CHECKS:
        if checks[name] != "passed":
            reasons.append(f"{name}_{checks[name]}")
    if data["channel"] == "stable":
        if data["review_approvals"] < 2:
            reasons.append("stable_requires_two_approvals")
        if data["mirror_readbacks"] < 3:
            reasons.append("stable_requires_three_mirror_readbacks")
        if not data["rollback_target"]:
            reasons.append("stable_requires_rollback_target")
    status = "eligible" if not reasons else "blocked"
    receipt = {
        "schema": "sam.install-release-decision.v1",
        "repository": data["repository"],
        "version": data["version"],
        "channel": data["channel"],
        "artifact_sha256": artifact["sha256"],
        "decision": status,
        "reason_codes": reasons,
        "side_effects_performed": False,
    }
    receipt["decision_sha256"] = hashlib.sha256(_canonical(receipt)).hexdigest()
    return receipt


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("evidence", type=Path, nargs="?")
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args(argv)
    if args.self_test:
        sample = {"schema": SCHEMA, "repository": "Ivan-VHS/DAK", "version": "0.1.0",
                  "channel": "stable", "artifact": {"name": "dak.iso", "size_bytes": 10,
                  "sha256": "a" * 64},
                  "checks": {name: "passed" for name in _CHECKS},
                  "review_approvals": 2, "mirror_readbacks": 3,
                  "rollback_target": "dak-0.0.9"}
        assert evaluate_evidence(sample)["decision"] == "eligible"
        sample["checks"]["signature"] = "unknown"
        assert evaluate_evidence(sample)["decision"] == "blocked"
        print("SAM installer release gate self-test: PASS")
        return 0
    if not args.evidence:
        parser.error("evidence JSON is required")
    try:
        decision = evaluate_evidence(json.loads(args.evidence.read_text(encoding="utf-8")))
    except (OSError, json.JSONDecodeError, GateError) as error:
        print(f"sam-install-release-gate: {error}", file=sys.stderr)
        return 2
    print(json.dumps(decision, ensure_ascii=False, indent=2))
    return 0 if decision["decision"] == "eligible" else 3


if __name__ == "__main__":
    raise SystemExit(main())
