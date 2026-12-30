# SAM: Local Ecosystem Control Center

> A local-first control center and command-line interface for inspecting repository workflows, applying delivery policies and coordinating a configured repository fleet.

**English** · [Українська](README.uk.md) · [Русский](README.ru.md) · [简体中文](README.zh-CN.md)

## What SAM provides

- A local Control Center for the bundled browser workbenches.
- A command-line interface for verification, audit and environment diagnostics.
- Repository-fleet inventory, audit and dry-run operations.
- Workflow and policy inspection based on repository-local configuration.
- Structured reports intended to make repository state and delivery decisions traceable.

## Local-only desktop mode

Start the Control Center from the repository root:

~~~bash
python sam_app.py
~~~

By default, SAM binds only to the loopback interface at 127.0.0.1 on port 4170 and can open the local interface in a browser. It does not expose the Control Center on remote network interfaces.

To run without opening a browser:

~~~bash
python sam_app.py ui --no-browser
~~~

## CLI commands

SAM also exposes read-only and dry-run oriented maintenance commands:

~~~bash
python sam_app.py verify
python sam_app.py audit
python sam_app.py doctor
python sam_app.py fleet-list
python sam_app.py fleet-audit
python sam_app.py fleet-dry-run
~~~

Workflow YAML validation requires PyYAML. Install the version pinned in the CLI's diagnostic message when that optional operation is needed.

## Safety and scope

Fleet inspection and dry-run commands report state and proposed work; they do not imply that repositories were changed. A successful audit is not a substitute for reviewing the resulting evidence, permissions or pull-request policy. SAM's local web server is loopback-only.

## Project structure

- sam_app.py — local Control Center entry point.
- tools/samctl.py — command-line control plane.
- .github/ — repository fleet configuration and workflow policies.
- docs/ — architecture and operator documentation.

## Documentation

- [Control Center overview](CONTROL_CENTER.md)
- [Architecture](ARCHITECTURE.md)
- [Getting started](GETTING_STARTED.md)

## Contributing and license

See [CONTRIBUTING.md](CONTRIBUTING.md), [SECURITY.md](SECURITY.md) and [LICENSE](LICENSE).

## ChatGPT and GitHub MCP integration

SAM includes a write-enabled, all-toolsets GitHub MCP profile and a local Git/worktree MCP bridge for ChatGPT desktop and Codex hosts. The Windows installer configures GitHub, SAM local operations and Builder-UPT tools without committing credentials. See [the integration guide](docs/CHATGPT_GITHUB_BRIDGE_V1.md) for authentication, permissions, setup and safety boundaries.
