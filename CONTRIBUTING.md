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
