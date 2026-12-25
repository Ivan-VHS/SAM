#!/usr/bin/env python3
"""Validate the 200-item SAM application/release standard and its evidence syntax."""
from __future__ import annotations
import argparse, json, re
from collections import Counter
from pathlib import Path, PurePosixPath
from typing import Any

DEFAULT_STANDARD = Path("docs/standards/ENGINEERING_AND_RELEASE_200.md")
ITEM_RE = re.compile(r"^\s*-\s+\[(?P<state>[ xX~-])\]\s+\*\*(?P<item>[AB]\d{3})\*\*\s+(?P<body>.+?)\s*$")
EVIDENCE_RE = re.compile(r"\bEvidence:\s*(\S+)")
REASON_RE = re.compile(r"(?:—|--)\s*(?:Partial|N/?A)\s*:\s*(\S.+)$", re.IGNORECASE)

def _safe_path(root: Path, value: str) -> Path | None:
    raw = value.strip().strip(chr(96) + "'\".,;").replace("\\", "/")
    if not raw or raw.startswith("/") or "\x00" in raw:
        return None
    parsed = PurePosixPath(raw)
    if any(part in {"", ".", ".."} for part in parsed.parts):
        return None
    candidate = (root / Path(*parsed.parts)).resolve()
    try:
        candidate.relative_to(root.resolve())
    except ValueError:
        return None
    return candidate

def audit_standard(root: Path, standard_path: Path = DEFAULT_STANDARD) -> dict[str, Any]:
    root = root.resolve()
    path = standard_path if standard_path.is_absolute() else root / standard_path
    errors: list[str] = []
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except (OSError, UnicodeError) as error:
        return {"schema":"sam.engineering-release-200-audit.v1","ok":False,
                "errors":[f"cannot read standard: {error}"],"warnings":[]}

    records: dict[str, dict[str, str]] = {}
    duplicates: list[str] = []
    current_part = ""
    for line_number, line in enumerate(lines, start=1):
        if line.startswith("## Часть A."): current_part = "A"
        elif line.startswith("## Часть B."): current_part = "B"
        match = ITEM_RE.match(line)
        if match is None: continue
        item, state, body = match.group("item"), match.group("state").casefold(), match.group("body")
        if item in records:
            duplicates.append(item)
            errors.append(f"line {line_number}: duplicate item id {item}")
            continue
        if current_part != item[0]:
            errors.append(f"line {line_number}: {item} appears under part {current_part or '<none>'}")
        records[item] = {"state":state,"body":body,"line":str(line_number)}
        if state == "x":
            evidence = EVIDENCE_RE.search(body)
            if evidence is None:
                errors.append(f"{item}: completed item requires Evidence: repository/path")
            else:
                evidence_path = _safe_path(root, evidence.group(1))
                if evidence_path is None: errors.append(f"{item}: evidence path is unsafe")
                elif not evidence_path.is_file(): errors.append(f"{item}: evidence file does not exist: {evidence.group(1)}")
        elif state == "~" and REASON_RE.search(body) is None:
            errors.append(f"{item}: partial item requires '— Partial: reason'")
        elif state == "-" and REASON_RE.search(body) is None:
            errors.append(f"{item}: not-applicable item requires '— N/A: reason'")

    expected = {f"A{i:03d}" for i in range(1,101)} | {f"B{i:03d}" for i in range(1,101)}
    found = set(records)
    missing = sorted(expected - found)
    unexpected = sorted(found - expected)
    if missing: errors.append("missing item ids: " + ", ".join(missing))
    if unexpected: errors.append("unexpected item ids: " + ", ".join(unexpected))
    counts = Counter(record["state"] for record in records.values())
    sections = {
        section: {
            "total":sum(1 for item in records if item.startswith(section)),
            "completed":sum(1 for item,record in records.items() if item.startswith(section) and record["state"]=="x"),
            "partial":sum(1 for item,record in records.items() if item.startswith(section) and record["state"]=="~"),
            "not_applicable":sum(1 for item,record in records.items() if item.startswith(section) and record["state"]=="-"),
        } for section in ("A","B")
    }
    standard_value = path.relative_to(root).as_posix() if path.is_relative_to(root) else str(path)
    return {
        "schema":"sam.engineering-release-200-audit.v1","standard":standard_value,"items":len(records),
        "counts":{"open":counts[" "],"completed":counts["x"],"partial":counts["~"],"not_applicable":counts["-"]},
        "sections":sections,"missing_ids":missing,"duplicate_ids":sorted(set(duplicates)),
        "warnings":[],"errors":errors,"ok":not errors and len(records)==200,
    }

def main() -> int:
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root",type=Path,default=Path(__file__).resolve().parents[1])
    parser.add_argument("--standard",type=Path,default=DEFAULT_STANDARD)
    parser.add_argument("--check",action="store_true")
    parser.add_argument("--require-complete",action="store_true")
    parser.add_argument("--json-out",type=Path)
    args=parser.parse_args()
    report=audit_standard(args.root,args.standard)
    rendered=json.dumps(report,ensure_ascii=False,indent=2)
    print(rendered)
    if args.json_out:
        args.json_out.parent.mkdir(parents=True,exist_ok=True)
        args.json_out.write_text(rendered+"\n",encoding="utf-8")
    if args.check and not report.get("ok",False): return 1
    if args.require_complete and report.get("counts",{}).get("completed")!=200: return 1
    return 0

if __name__=="__main__": raise SystemExit(main())
