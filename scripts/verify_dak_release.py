#!/usr/bin/env python3
"""Fail-closed SAM release gate for a DAKEXE v1 artifact."""
from __future__ import annotations
import argparse, hashlib, json, subprocess, sys
from datetime import datetime, timezone
from pathlib import Path

def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("artifact", type=Path)
    parser.add_argument("--verifier", default="dak-exec")
    parser.add_argument("--receipt", type=Path)
    args = parser.parse_args()
    if not args.artifact.is_file():
        print("SAM DAK gate: artifact is missing", file=sys.stderr)
        return 2
    try:
        result = subprocess.run([args.verifier, "verify", str(args.artifact)],
                                check=False, capture_output=True, text=True, timeout=120)
    except (OSError, subprocess.TimeoutExpired) as exc:
        print(f"SAM DAK gate: verifier unavailable or timed out: {exc}", file=sys.stderr)
        return 2
    if result.returncode != 0:
        if result.stderr:
            print(result.stderr, end="", file=sys.stderr)
        print("SAM DAK gate: reject artifact", file=sys.stderr)
        return 1
    digest = hashlib.sha256(args.artifact.read_bytes()).hexdigest()
    receipt = {
        "schema": "sam.dak-release-receipt.v1",
        "artifact_path": str(args.artifact),
        "artifact_size": args.artifact.stat().st_size,
        "sha256": digest,
        "verifier_exit_code": result.returncode,
        "format_version": "1.0",
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "publisher_authentication": "not-established-by-sha256"
    }
    destination = args.receipt or args.artifact.with_suffix(args.artifact.suffix + ".sam-receipt.json")
    destination.write_text(json.dumps(receipt, indent=2, sort_keys=True) + "\\n", encoding="utf-8")
    print(f"SAM DAK gate: verified (integrity only); receipt: {destination}")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
