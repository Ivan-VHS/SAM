# SAM ↔ VHS Agent ↔ GitHub Bridge v1

## Architecture

This integration gives an MCP-enabled VHS Agent desktop/Codex host three connected layers:

1. **Official GitHub MCP** — all available GitHub MCP toolsets, including repository, Git, issue, pull-request, Actions, governance and security tools.
2. **SAM local workbench** — local Git worktrees, bounded repository file access and SAM Actuator status through MCP stdio.
3. **Builder-UPT** — local toolchain diagnostics, project inspection, deterministic build plans, confirmed builds and package creation.

SAM coordinates the local workbench. Builder-UPT remains the build planner and executor. The official GitHub MCP server remains the remote GitHub API adapter. No token or private key is committed.

## What full access means

The GitHub MCP profile requests all toolsets and does not enable read-only mode. This makes all upstream toolsets available to the host; it does not create GitHub authority. Effective access is the intersection of the authenticated identity, token or App permissions, repository role, selected App installations, organization/enterprise policy and upstream tool support.

The installed GitHub App currently has admin/push access to SAM and Builder-UPT. The local GitHub CLI identity may have a different scope set; check it with gh auth status. Ask for additional OAuth scopes only when a specific operation needs them and GitHub allows them. Branch protection, required checks, required reviews and organization policy are never bypassed.

## Persistent authentication

The Windows launcher uses GitHub CLI as a token broker:

- Sign in with gh auth login --hostname github.com --git-protocol https --web.
- Each time the MCP process starts, the launcher obtains the current token from gh auth token.
- The token is passed to the official server through the child process environment only. It is not saved in the repository, Codex config or command-line arguments.
- GitHub CLI keeps its authenticated session across host restarts while that session remains valid. Re-authenticate if GitHub revokes, expires or requires renewed approval.

For a dedicated unattended service, prefer a GitHub App with only the required repository permissions and a managed private key. Never hardcode a personal token.

## Windows installation

Requirements: Python 3.11+, Git, GitHub CLI, Docker Desktop running, and the VHS Agent desktop app or a Codex MCP host.

Authenticate and verify GitHub:

~~~powershell
gh auth login --hostname github.com --git-protocol https --web
gh auth status --hostname github.com
~~~

For expanded classic OAuth scopes, GitHub CLI can request additional permissions. GitHub or an organization can reject restricted scopes:

~~~powershell
gh auth refresh --hostname github.com --scopes repo,workflow,admin:repo_hook,delete_repo,project,gist,read:org,write:org,admin:org
~~~

Never paste the resulting token into chat or commit it.

Place local clones of SAM and Builder-UPT under one parent directory, for example D:\src. From the SAM clone run:

~~~powershell
Set-ExecutionPolicy -Scope Process Bypass
.\scripts\install-vhs-agent-bridge.ps1 -WorkspaceRoot "D:\src"
~~~

The installer updates only its own marked block in %USERPROFILE%\.codex\config.toml and preserves other MCP entries. It registers:

- github — official GitHub MCP server with GITHUB_TOOLSETS=all;
- sam_local — local Git and SAM operations;
- builder_upt — Builder-UPT operations when its checkout is found beneath the workspace root.

Restart the configured VHS Agent-compatible MCP host or Codex. In the desktop app open Settings → MCP servers, restart the host, and inspect the available tools. The local tools run on Windows while the host and MCP processes are running.

## SAM local tools

The server provides repository discovery, Git status, branches, recent log, fetch, diffstat, branch creation, fast-forward-only pull, explicit-path staging, commit of the staged set, non-force push, UTF-8 file read/write and SAM Actuator status.

All paths are confined to SAM_WORKSPACE_ROOTS. File tools block .git internals, known credential files and private-key extensions. File writes, branch creation, staging, commits, pulls and pushes require confirmed=true. Staging accepts exact files, not directories. Commits include only already-staged changes and reject known credential filenames. Push never uses force and remains subject to GitHub branch rules.

## Builder-UPT tools

The Builder-UPT server provides doctor, inspect, plan, build and package. Project paths are confined to BUILDER_UPT_ALLOWED_ROOTS. Build actions call the existing Builder-UPT CLI and validated builder-upt.json manifest; they require confirmed=true. Package creation also requires confirmed=true. The MCP server does not expose arbitrary shell commands or a second build engine.

## Verification

In the SAM checkout:

~~~powershell
python tools/check_mcp_profile.py
python -m unittest discover -s tests -p "test_local_mcp_bridge.py" -v
~~~

Builder-UPT:

~~~powershell
python -m unittest discover -s tests -p "test_mcp_server.py" -v
~~~

The host MCP list should show github, sam_local and builder_upt. In the desktop app, open Settings → MCP servers or use /mcp where supported.

## VHS Agent web and local desktop

A local stdio server is not visible to VHS Agent web because browser chats do not read local Codex config files. The VHS Agent desktop app, Codex CLI and IDE extension share the local Codex MCP configuration. Custom MCP apps on VHS Agent web are a separate hosted-connection path and their availability depends on the VHS Agent workspace plan and policy. Never publish the local SAM stdio server directly to the public Internet.

The first-party GitHub connector already connected to this VHS Agent account remains a separate account-level connection. The local bridge adds access to local worktrees and the Builder-UPT execution environment.

## Recovery and revocation

- Check identity: gh auth status.
- Refresh authorization: gh auth refresh.
- Sign out: gh auth logout --hostname github.com.
- Pull server image: docker pull ghcr.io/github/github-mcp-server.
- Remove only the SAM-managed block from ~/.codex/config.toml to disable the local MCP launchers.
- Revoke the GitHub App/OAuth installation in GitHub settings to withdraw remote access.

## Boundaries

No integration can make access non-revocable or guarantee uptime through GitHub policy changes, session expiry, service outages or a stopped local computer. The bridge gives all toolsets the official server exposes, but GitHub still decides every API permission. It does not disable safety controls, bypass protected branches or grant privileges the authenticated account does not have.
