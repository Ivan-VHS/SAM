#!/usr/bin/env python3
"""Launch the SAM Ecosystem App's local Control Center."""

from __future__ import annotations

import argparse
import ipaddress
import socket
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
        if urlsplit(self.path).path == "/":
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
    parser.add_argument("--host", default="127.0.0.1", help="loopback host only (default: 127.0.0.1)")
    parser.add_argument("--port", type=int, default=4170, help="local HTTP port (default: 4170)")
    parser.add_argument("--no-browser", action="store_true", help="do not open a browser tab")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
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
