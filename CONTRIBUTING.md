# Contributing to SAM

## Change boundaries

Reaper remains the canonical readable merge policy. Only the GitHub adapter performs network-side effects, and it requests auto-merge rather than performing an immediate merge. Keep language adapters behaviorally equivalent and fail closed when required review or check evidence is missing or ambiguous.

## Local verification

Use the Make targets for the implementation surfaces you change:

```sh
make sam-verify
make test-go
make test-rust
make test-ts
```

The full `make test-all` target requires the optional language toolchains and, for database tests, a configured `SAM_DATABASE_URL`. Consult the polyglot CI workflow before adding another required toolchain.

## Pull requests

Document policy changes, adapter parity, idempotency, permissions and rollback. Add deterministic tests. Do not include credentials, generated binaries, local databases, package caches or unrelated changes.

## Shared Ivan-VHS style contract

Apply the shared [Ivan-VHS / Infernal Systems Manifesto](IVAN_VHS_STYLE_MANIFESTO.md) and repository [AI context](SYSTEM_CONTEXT.prompt). This shared layer supplements, and never weakens, this repository's local architecture, safety, security, licensing, API/ABI, source-of-truth and verification requirements. Reuse existing capabilities before introducing new subsystems; keep side effects, resource limits and maturity evidence explicit; update tests and documentation with affected contracts.

## Local shared-style check

Run the contract guard directly with `bash scripts/validate_ivan_vhs_style.sh`. For automatic local execution, install the development-only pre-commit tool and activate the repository hook:

```sh
python -m pip install pre-commit
pre-commit install
pre-commit run --all-files
```

The same repository-contract guard runs in GitHub Actions. Pre-commit is a development tool, not an application/runtime dependency.
