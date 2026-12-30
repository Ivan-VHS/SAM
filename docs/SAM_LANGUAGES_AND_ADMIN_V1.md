# SAM language and administration contract v1

SAM uses two deliberately different language surfaces. They are integrated into the same product and release path, but they do not compete for authority.

## Reaper — canonical policy language

Reaper is the language-semantics and human-readable policy authority. SAM consumes the upstream `Ivan-VHS/Reaper` reference runtime at immutable commit `577bc5d8b55b4a1ca93b3d509ded20205d976ce3`. The pin is shared with the GitHub Actions adoption job.

`samctl language install` creates an isolated `.sam-runtime/reaper` virtual environment and installs that exact source snapshot without modifying the system Python installation. `samctl language verify` checks the runtime CLI and executes SAM's Reaper contract smoke cases. In CI, the already-pinned environment can be selected through `SAM_REAPER_PYTHON`.

The SAM repository does not duplicate or claim to implement the Reaper compiler. The native full-language compiler/runtime remains an upstream project capability with its own documented feature boundary. SAM integration is a pinned reference-runtime adopter and conformance surface.

## SAM Integration Language (SIL) — declarative integration contract

SIL 1 (`.sil`) is a small declarative language for describing SAM's named integration boundaries. It parses strict `key = value` declarations and compiles them into deterministic JSON, including source and contract SHA-256 digests.

SIL supports only the registered adapters `github-cli`, `reaper-runtime`, and `sam-local`. It does not evaluate arbitrary expressions, interpolate variables, load dynamic modules, start a shell, invoke commands, or store credentials. An adapter declaration is metadata and is not itself authorization to perform an operation.

Every write integration must declare idempotency and explicit confirmation. Contract paths must be repository-relative, regular files and must not traverse or follow symlinks outside the repository. Timeouts are bounded to 1–60,000 ms.

```sh
python tools/samctl.py integration validate
python tools/samctl.py integration compile
```

The canonical manifest is `integrations/sam.sil`.

## Managed operations and strict retirement

`contracts/managed_ops.v1.json` is the local registry for SAM-owned workflow references and CLI entries. A retirement marks one registry row as retired and records a reason and UTC audit event; it does not remove the referenced source file or change GitHub configuration.

```sh
python tools/samctl.py admin validate
python tools/samctl.py admin checks list
python tools/samctl.py admin cli list
python tools/samctl.py admin checks retire <id> --reason "duplicate local registry entry"
python tools/samctl.py admin checks retire <id> --reason "duplicate local registry entry" --apply --confirm <id>
```

Retirement is preview-only unless `--apply` is provided. The confirmation must exactly match the resource ID. Externally owned rows are not retireable by SAM.

`admin cleanup` is also preview-only by default. Its destructive mode is limited to regular files inside `.sam-cache/`, `.sam-generated/` and `.sam-logs/`:

```sh
python tools/samctl.py admin cleanup
python tools/samctl.py admin cleanup --apply --confirm CLEAN-SAM
```

The cleanup command refuses a symlink root, does not follow symlink directories or files, and checks that each resolved candidate remains inside the repository. It does not target source, tests, build configuration, workflows, `.sam-runtime`, credentials, or user data.

## Non-negotiable boundary

This local administration layer cannot remove GitHub branch protection, GitHub-hosted required checks, review requirements, repository rulesets, or external tools. It cannot delete workflow files. SAM continues to request GitHub auto-merge only; GitHub remains the authority for approvals, checks, branch protection and final merge state.
