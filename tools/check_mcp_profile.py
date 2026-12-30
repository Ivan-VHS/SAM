#!/usr/bin/env python3
"""Validate this repository's read-only GitHub MCP profile.

Static mode checks the committed configuration. When MCP_GITHUB_TOKEN is set,
live mode also performs MCP initialize (health), tools/list, and a safe
get_file_contents tools/call against this repository.
"""
from __future__ import annotations

import json
import os
import sys
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ENDPOINT = "https://api.githubcopilot.com/mcp/"
PROTOCOL_VERSION = "2025-11-25"
READ_ONLY_TOOLS = {
    "get_file_contents", "get_commit", "list_branches", "list_commits",
    "search_code", "list_pull_requests", "pull_request_read",
    "actions_list", "actions_get",
}


def fail(message: str) -> "None":
    print(f"MCP profile check FAILED: {message}", file=sys.stderr)
    raise SystemExit(1)


def read_json(path: Path) -> dict:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        fail(f"cannot read valid JSON from {path.relative_to(ROOT)}: {exc}")


def decode_response(raw: bytes, content_type: str) -> dict | None:
    text = raw.decode("utf-8", errors="replace").strip()
    if not text:
        return None
    if "text/event-stream" in content_type:
        for line in text.splitlines():
            if line.startswith("data:"):
                payload = line[5:].strip()
                if payload and payload != "[DONE]":
                    try:
                        return json.loads(payload)
                    except json.JSONDecodeError:
                        continue
        return None
    try:
        return json.loads(text)
    except json.JSONDecodeError as exc:
        fail(f"endpoint returned neither JSON nor a parseable MCP event: {exc}")


def live_check(manifest: dict, server: dict, expected_tools: list[str]) -> None:
    token = os.environ.get("MCP_GITHUB_TOKEN", "").strip()
    if not token:
        print("LIVE CHECK SKIPPED: set repository Actions secret MCP_GITHUB_TOKEN "
              "to a fine-grained token restricted to this repository.")
        return

    session_id: str | None = None
    negotiated_version = PROTOCOL_VERSION

    def rpc(method: str, params: dict | None = None, request_id: int | None = None):
        nonlocal session_id, negotiated_version
        payload: dict = {"jsonrpc": "2.0", "method": method}
        if request_id is not None:
            payload["id"] = request_id
        if params is not None:
            payload["params"] = params
        headers = {
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "Accept": "application/json, text/event-stream",
        }
        if method != "initialize":
            headers["MCP-Protocol-Version"] = negotiated_version
        if session_id:
            headers["Mcp-Session-Id"] = session_id
        request = urllib.request.Request(
            ENDPOINT, data=json.dumps(payload).encode("utf-8"),
            headers=headers, method="POST",
        )
        try:
            with urllib.request.urlopen(request, timeout=25) as response:
                session_id = response.headers.get("Mcp-Session-Id", session_id)
                return decode_response(response.read(), response.headers.get("Content-Type", ""))
        except urllib.error.HTTPError as exc:
            body = exc.read(1200).decode("utf-8", errors="replace")
            fail(f"MCP {method} returned HTTP {exc.code}: {body}")
        except (urllib.error.URLError, TimeoutError) as exc:
            fail(f"MCP {method} endpoint is unreachable: {exc}")

    print("LIVE 1/3: initialize / health")
    init = rpc("initialize", {
        "protocolVersion": PROTOCOL_VERSION,
        "capabilities": {},
        "clientInfo": {"name": "mcp-profile-ci", "version": "1.0.0"},
    }, request_id=1)
    if not init or init.get("error") or not init.get("result", {}).get("protocolVersion"):
        fail(f"initialize did not return a valid MCP result: {init}")
    negotiated_version = init["result"]["protocolVersion"]
    rpc("notifications/initialized")

    print("LIVE 2/3: tools/list")
    listed = rpc("tools/list", {}, request_id=2)
    if not listed or listed.get("error"):
        fail(f"tools/list failed: {listed}")
    actual = sorted(tool.get("name", "") for tool in listed.get("result", {}).get("tools", []))
    expected = sorted(expected_tools)
    if actual != expected:
        fail(f"tools/list mismatch; expected {expected}, received {actual}")

    print("LIVE 3/3: tools/call get_file_contents")
    owner, repo = manifest["repository"].split("/", 1)
    called = rpc("tools/call", {
        "name": "get_file_contents",
        "arguments": {"owner": owner, "repo": repo, "path": "README.md"},
    }, request_id=3)
    if not called or called.get("error") or called.get("result", {}).get("isError"):
        fail(f"tools/call get_file_contents failed: {called}")
    result = called.get("result", {})
    content = result.get("content", [])
    structured = result.get("structuredContent")
    if not content and not structured:
        fail("tools/call completed but returned no README content")
    print(f"LIVE PASS: repository access confirmed for {manifest['repository']}")


def main() -> int:
    manifest = read_json(ROOT / ".github" / "mcp-profile.json")
    config = read_json(ROOT / ".github" / "mcp.json")
    expected_repo = os.environ.get("MCP_EXPECTED_REPOSITORY", "").strip()
    if not expected_repo:
        fail("MCP_EXPECTED_REPOSITORY must be set (the workflow pins it to this repo)")
    if manifest.get("schema_version") != 1:
        fail("unsupported schema_version")
    if manifest.get("repository") != expected_repo:
        fail(f"profile repository must be {expected_repo}, got {manifest.get('repository')!r}")
    if manifest.get("endpoint") != ENDPOINT or manifest.get("read_only") is not True:
        fail("manifest must use the official endpoint and read_only=true")

    servers = config.get("mcpServers")
    if not isinstance(servers, dict) or len(servers) != 1:
        fail("mcp.json must define exactly one repository MCP server")
    server_name, server = next(iter(servers.items()))
    if server.get("type") != "http" or server.get("url") != ENDPOINT:
        fail("server must use the official Streamable HTTP endpoint")
    if server.get("tools") != manifest.get("tools"):
        fail("host tools allowlist and manifest tools list differ")
    tools = manifest.get("tools")
    if not isinstance(tools, list) or not tools or len(tools) != len(set(tools)):
        fail("tools must be a non-empty unique list")
    if "*" in tools or set(tools) - READ_ONLY_TOOLS:
        fail("tool allowlist contains wildcard or an unapproved/non-read-only tool")
    headers = server.get("headers", {})
    if headers.get("X-MCP-Tools") != ",".join(tools):
        fail("X-MCP-Tools must exactly match the manifest allowlist")
    if headers.get("X-MCP-Readonly", "").lower() != "true":
        fail("X-MCP-Readonly must be true")
    if headers.get("Authorization") != "Bearer ${COPILOT_MCP_GITHUB_TOKEN}":
        fail("Authorization must reference the per-repository COPILOT_MCP_GITHUB_TOKEN secret")
    if manifest.get("health_check") != "initialize":
        fail("health_check must use MCP initialize (the remote service does not promise /healthz)")
    if manifest.get("smoke_call") != "get_file_contents:README.md":
        fail("smoke_call must be the safe README read")

    print(f"STATIC PASS: {expected_repo}; {len(tools)} read-only tools; no wildcard/write tools")
    live_check(manifest, server, tools)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
