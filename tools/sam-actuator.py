#!/usr/bin/env python3
"""SAM GitHub Actuator command surface, routed by the main SAM application."""
from __future__ import annotations
import argparse
import json
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from sam.actuator.ledger import read_events
from sam.actuator.policy import probe_architectural_conformance
from sam.actuator.service import build_overview

def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="sam actuator", description="SAM GitHub Actuator control surface.")
    parser.add_argument("command", choices=("status", "verify", "events"), help="read-only Actuator operation")
    parser.add_argument("--repo", default=".", help="SAM repository root")
    parser.add_argument("--format", choices=("text", "json"), default="text")
    parser.add_argument("--limit", type=int, default=20, help="number of recent events to display")
    return parser

def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    root = Path(args.repo).resolve()
    if args.command == "status":
        result = build_overview(root)
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0 if result["state"] == "OPERATIONAL" else 1
    if args.command == "verify":
        architecture = probe_architectural_conformance(root)
        if not architecture.ok:
            print(json.dumps({"valid": False, "code": architecture.code, "details": architecture.details}, indent=2))
            return 2
        print(json.dumps(architecture.value, ensure_ascii=False, indent=2))
        return 0 if architecture.value["valid"] else 1
    if args.command == "events":
        ledger = read_events(root / ".actuator" / "state" / "events.jsonl", limit=args.limit)
        if not ledger.ok:
            print(json.dumps({"valid": False, "code": ledger.code, "details": ledger.details}, indent=2))
            return 2
        print(json.dumps({"valid": True, "events": ledger.value}, ensure_ascii=False, indent=2))
        return 0
    return 2

if __name__ == "__main__":
    raise SystemExit(main())
