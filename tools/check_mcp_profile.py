#!/usr/bin/env python3
"""Validate SAM's write-enabled GitHub MCP profile without storing credentials."""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ENDPOINT = "https://api.githubcopilot.com/mcp/"
PROFILE_SCHEMA = 2


def fail(message: str) -> "None":
    print(f"MCP profile check FAILED: {message}", file=sys.stderr)
    raise SystemExit(1)


def read_json(path: Path) -> dict:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        fail(f"cannot read valid JSON from {path.relative_to(ROOT)}: {exc}")
    if not isinstance(value, dict):
        fail(f"{path.relative_to(ROOT)} must contain a JSON object")
    return value


def main() -> int:
    manifest = read_json(ROOT / ".github" / "mcp-profile.json")
    config = read_json(ROOT / ".github" / "mcp.json")
    if manifest.get("schema_version") != PROFILE_SCHEMA:
        fail(f"unsupported schema_version; expected {PROFILE_SCHEMA}")
    if manifest.get("repository") != "Ivan-VHS/SAM":
        fail("profile repository must be Ivan-VHS/SAM")
    if manifest.get("endpoint") != ENDPOINT:
        fail("profile must use the official GitHub MCP endpoint")
    if manifest.get("read_only") is not False or manifest.get("access_mode") != "write-enabled":
        fail("profile must explicitly declare write-enabled access")
    if manifest.get("toolsets") != ["all"]:
        fail("profile must expose the official all-toolsets profile")
    if manifest.get("auth_mode") not in {"host-oauth", "github-cli-token-broker"}:
        fail("unsupported authentication mode")
    if manifest.get("credentials_in_repository") is not False:
        fail("credentials must never be stored in the repository")

    servers = config.get("mcpServers")
    if not isinstance(servers, dict) or set(servers) != {"github-sam"}:
        fail("mcp.json must define exactly one canonical github-sam server")
    server = servers["github-sam"]
    if server.get("type") != "http" or server.get("url") != ENDPOINT:
        fail("github-sam must use the official Streamable HTTP endpoint")
    if server.get("headers") != {"X-MCP-Toolsets": "all"}:
        fail("server must enable all toolsets without embedding credentials or read-only flags")
    if "tools" in server or "Authorization" in server.get("headers", {}) or "X-MCP-Readonly" in server.get("headers", {}):
        fail("do not pin a read-only list or embed credentials in mcp.json")

    serialized = json.dumps({"manifest": manifest, "config": config}, ensure_ascii=False)
    if any(marker in serialized for marker in ("ghp_", "github_pat_", "Bearer ", "COPILOT_MCP_GITHUB_TOKEN")):
        fail("credential-like value detected in committed MCP configuration")

    print("STATIC PASS: official GitHub MCP endpoint; all toolsets; write-enabled profile; no committed credentials")
    print("AUTH NOTE: effective access remains bounded by GitHub identity, token/app permissions and organization policy.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
