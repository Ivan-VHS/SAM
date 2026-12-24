#!/usr/bin/env python3
"""Portable SAM Suite launcher."""

from __future__ import annotations

import argparse
import functools
import os
import subprocess
import sys
import webbrowser
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SAM_ROOT = ROOT / "SAM"
MEMENTO_ROOT = ROOT / "MEMENTO"
REAPER_ROOT = ROOT / "ReaperRuntime"
YNIFED_CONTRACTS = ROOT / "Contracts" / "Ynifed"


def sam(arguments: list[str]) -> int:
    cli = SAM_ROOT / "tools" / "samctl.py"
    if not cli.is_file():
        print("SAM CLI is missing from this bundle.", file=sys.stderr)
        return 2
    return subprocess.run([sys.executable, str(cli), *arguments], cwd=SAM_ROOT, check=False).returncode


def memento(host: str, port: int, open_browser: bool) -> int:
    if not (MEMENTO_ROOT / "index.html").is_file():
        print("MEMENTO PWA is missing from this bundle.", file=sys.stderr)
        return 2
    handler = functools.partial(SimpleHTTPRequestHandler, directory=str(MEMENTO_ROOT))
    server = ThreadingHTTPServer((host, port), handler)
    address = f"http://{host}:{port}"
    print(f"MEMENTO is running at {address}. Press Ctrl+C to stop.")
    if open_browser:
        webbrowser.open(address)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nMEMENTO server stopped.")
    finally:
        server.server_close()
    return 0


def ynifed() -> int:
    if not YNIFED_CONTRACTS.is_dir():
        print("Ynifed adapter contracts are missing.", file=sys.stderr)
        return 2
    contracts = sorted(YNIFED_CONTRACTS.glob("*.rpr"))
    if not contracts:
        print("No Ynifed contract files were found.", file=sys.stderr)
        return 2

    env = os.environ.copy()
    env["PYTHONPATH"] = str(REAPER_ROOT) + os.pathsep + env.get("PYTHONPATH", "")
    for source in contracts:
        result = subprocess.run(
            [sys.executable, "-m", "reaper", "--check", str(source)],
            cwd=REAPER_ROOT, env=env, check=False,
        )
        if result.returncode:
            return result.returncode

    if not (ROOT / "Ynifed" / "README.md").is_file():
        print("Ynifed Reaper integration contracts: PASS.")
        print("Independent Ynifed application/runtime is not included in this bundle.")
    else:
        print("Ynifed contracts: PASS. Independent source is in ./Ynifed.")
    return 0


def doctor() -> int:
    checks = {
        "Python 3.10+": sys.version_info >= (3, 10),
        "SAM CLI": (SAM_ROOT / "tools" / "samctl.py").is_file(),
        "MEMENTO PWA": (MEMENTO_ROOT / "index.html").is_file(),
        "Reaper runtime": (REAPER_ROOT / "reaper" / "__init__.py").is_file(),
        "Ynifed adapter": (YNIFED_CONTRACTS / "ynifed.rpr").is_file(),
    }
    failed = False
    for label, passed in checks.items():
        print(f"{'OK' if passed else 'MISSING':8} {label}")
        failed = failed or not passed
    print("Optional YAML validator: python -m pip install -r requirements.txt")
    print("Live GitHub actions require gh, jq, Bash and authenticated gh CLI.")
    return 1 if failed else 0


def main() -> int:
    args = list(sys.argv[1:])
    if args and args[0] == "sam":
        return sam(args[1:])

    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    web = commands.add_parser("memento", help="serve the installable MEMENTO PWA")
    web.add_argument("--host", default="127.0.0.1")
    web.add_argument("--port", type=int, default=4173)
    web.add_argument("--no-browser", action="store_true")
    commands.add_parser("ynifed", help="check the available Ynifed/Reaper contracts")
    commands.add_parser("doctor", help="check bundle components")
    parsed = parser.parse_args(args)

    if parsed.command == "memento":
        return memento(parsed.host, parsed.port, not parsed.no_browser)
    if parsed.command == "ynifed":
        return ynifed()
    if parsed.command == "doctor":
        return doctor()
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
