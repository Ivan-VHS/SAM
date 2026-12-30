# SAM Integration Language (SIL) v1

SIL is a strict declarative language for SAM integration metadata. The canonical source is `integrations/sam.sil`; the compiler and parser live in `sam/sil.py`.

## Grammar

```text
sil 1
integration <lowercase-id> {
    adapter = <registered-adapter>
    direction = read | write
    contract = "repository/relative/path"
    capabilities = ["namespace:verb", ...]
    idempotency = required | not_applicable
    timeout_ms = <integer 1..60000>
    requires_confirmation = true | false
    description = "optional text"
}
```

Values are JSON strings/arrays, booleans, bounded integers, or simple bare identifiers. `#` starts a comment outside strings. Blocks cannot nest; fields cannot repeat; unknown fields fail. Duplicate declaration IDs fail.

## Safety model

The only adapters are `github-cli`, `reaper-runtime`, and `sam-local`. The language has no `command`, `shell`, `run`, `exec`, `script`, environment, secret, credential or interpolation construct. Write declarations require both `idempotency = required` and `requires_confirmation = true`.

Contract references must be relative, repository-confined, non-symlink regular files. Compilation hashes the source and each referenced contract and emits normalized JSON with a fixed schema. It does not execute the adapters.

## Commands

- `samctl integration validate` parses and validates the canonical manifest.
- `samctl integration compile` writes the normalized representation to stdout.
- `python -m unittest tests.test_sil_language -v` runs the language conformance tests.
