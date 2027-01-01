#!/usr/bin/env python3
"""Read-only SVG size and XML integrity gate. Never rewrites or pads assets."""
from __future__ import annotations
import argparse, subprocess, sys, xml.etree.ElementTree as ET
from pathlib import Path
MIN_BYTES=205*1024
ROOT=Path(__file__).resolve().parents[2]

def tracked_svg_paths():
    result=subprocess.run(["git","-C",str(ROOT),"ls-files","-z","--","*.svg","*.SVG"],check=True,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
    return [ROOT / item.decode("utf-8",errors="strict") for item in result.stdout.split(b"\0") if item]

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check",action="store_true")
    parser.add_argument("--fix",action="store_true",help="disabled; use meaningful vector design work")
    args=parser.parse_args()
    if args.fix:
        print("ERROR: automatic SVG padding is disabled; run --check after meaningful edits.",file=sys.stderr)
        return 2
    try: files=tracked_svg_paths()
    except (OSError,subprocess.CalledProcessError) as exc:
        print(f"ERROR: cannot enumerate tracked SVGs: {exc}",file=sys.stderr);return 2
    errors=[]
    for path in files:
        rel=path.relative_to(ROOT).as_posix()
        try: data=path.read_bytes()
        except OSError as exc: errors.append(f"{rel}: read failed: {exc}");continue
        if len(data)<MIN_BYTES: errors.append(f"{rel}: {len(data)} bytes; minimum {MIN_BYTES} (205 × 1024)")
        try:
            root=ET.fromstring(data)
            if root.tag.rsplit("}",1)[-1].lower()!="svg": errors.append(f"{rel}: root element is not <svg>")
        except ET.ParseError as exc: errors.append(f"{rel}: malformed XML: {exc}")
        if b"ivh-svg-size-floor-manifest" in data: errors.append(f"{rel}: obsolete auto-padding manifest detected")
    if errors:
        print(f"FAIL: {len(errors)} issue(s) across {len(files)} SVG files")
        for error in errors: print(f" - {error}")
        return 1
    print(f"PASS: {len(files)} tracked SVGs meet 205 KiB and parse as SVG/XML")
    print("NOTE: rendering/accessibility require separate evidence.")
    return 0

if __name__=="__main__": raise SystemExit(main())
