#!/usr/bin/env python3
"""Launch the SAM Ecosystem App's local Control Center."""

from __future__ import annotations

import argparse
import json
import ipaddress
import socket
import subprocess
import sys
import webbrowser
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parent


def validate_loopback_host(value: str) -> str:
    if value.lower() == "localhost":
        return value
    try:
        address = ipaddress.ip_address(value)
    except ValueError as exc:
        raise ValueError("SAM binds to loopback only; use 127.0.0.1, ::1 or localhost") from exc
    if not address.is_loopback:
        raise ValueError("SAM binds to loopback only; remote network interfaces are not allowed")
    return value


class SamRequestHandler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(ROOT), **kwargs)

    def translate_path(self, path: str) -> str:
        candidate = Path(super().translate_path(path)).resolve()
        try:
            candidate.relative_to(ROOT.resolve())
        except ValueError:
            return str(ROOT / "__sam_not_found__")
        return str(candidate)

    def do_GET(self) -> None:
        request_path = urlsplit(self.path).path
        if request_path == "/api/v1/actuator/overview":
            try:
                from sam.actuator.service import build_overview
                payload = build_overview(ROOT)
                body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
                self.send_response(200)
            except Exception:
                body = json.dumps({
                    "schema": "sam.actuator.overview.v1",
                    "state": "ATTENTION_REQUIRED",
                    "error": "Actuator overview is unavailable.",
                }).encode("utf-8")
                self.send_response(500)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        if request_path == "/":
            self.path = "/control-center/"
        super().do_GET()


class LocalOnlyHTTPServer(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = True


class IPv6LocalOnlyHTTPServer(LocalOnlyHTTPServer):
    address_family = socket.AF_INET6


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Run SAM's local Control Center and bundled browser workbenches."
    )
    parser.add_argument(
        "command",
        nargs="?",
        default="ui",
        choices=("ui", "verify", "audit", "doctor", "fleet-list", "fleet-audit", "fleet-dry-run", "language-info", "language-install", "language-verify", "language-uninstall", "integration-validate", "integration-compile", "admin-validate", "checks-list", "cli-list", "cleanup-preview"),
        help="desktop Control Center or a read-only SAM control-plane command",
    )
    parser.add_argument("--host", default="127.0.0.1", help="loopback host only (default: 127.0.0.1)")
    parser.add_argument("--port", type=int, default=4170, help="local HTTP port (default: 4170)")
    parser.add_argument("--no-browser", action="store_true", help="do not open a browser tab")
    return parser


def _run_control_command(command: str, forwarded_args: list[str]) -> int:
    """Route safe local operations through SAM's canonical samctl command set."""
    command_map = {
        "verify": ["verify"],
        "audit": ["audit"],
        "doctor": ["doctor"],
        "fleet-list": ["fleet", "list"],
        "fleet-audit": ["fleet", "audit"],
        "fleet-dry-run": ["fleet", "dry-run"],
        "language-info": ["language", "info"],
        "language-install": ["language", "install"],
        "language-verify": ["language", "verify"],
        "language-uninstall": ["language", "uninstall"],
        "integration-validate": ["integration", "validate"],
        "integration-compile": ["integration", "compile"],
        "admin-validate": ["admin", "validate"],
        "checks-list": ["admin", "checks", "list"],
        "cli-list": ["admin", "cli", "list"],
        "cleanup-preview": ["admin", "cleanup"],
    }
    if command not in command_map:
        raise ValueError(f"unsupported SAM command: {command}")

    executable = ROOT / "tools" / "samctl.py"
    if not executable.is_file():
        print(f"SAM CLI entrypoint is missing: {executable}")
        return 2

    try:
        return subprocess.run(
            [sys.executable, str(executable), *command_map[command], *forwarded_args],
            cwd=ROOT,
            check=False,
        ).returncode
    except OSError as exc:
        print(f"Cannot start SAM control command: {exc}")
        return 2


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args, forwarded_args = parser.parse_known_args(argv)
    if args.command != "ui":
        if args.host != "127.0.0.1" or args.port != 4170 or args.no_browser:
            parser.error("UI options cannot be combined with a SAM control command")
        return _run_control_command(args.command, forwarded_args)
    if forwarded_args:
        parser.error("unexpected arguments for the UI command")

    try:
        host = validate_loopback_host(args.host)
    except ValueError as exc:
        parser.error(str(exc))
    if not 0 <= args.port <= 65535:
        parser.error("--port must be between 0 and 65535")

    try:
        server_type = IPv6LocalOnlyHTTPServer if ":" in host else LocalOnlyHTTPServer
        server = server_type((host, args.port), SamRequestHandler)
    except OSError as exc:
        parser.error(f"cannot start the local SAM server: {exc}")

    address, port = server.server_address[:2]
    url = f"http://{address if ':' not in address else '[' + address + ']'}:{port}/"
    print(f"SAM Ecosystem App: {url}")
    print("Local-only server. Press Ctrl+C to stop.")
    if not args.no_browser:
        webbrowser.open(url)

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopping SAM Ecosystem App.")
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
