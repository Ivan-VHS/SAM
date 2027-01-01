# DAK Shell integration contract

**Repository:** `Ivan-VHS/SAM`
**Status:** scoped integration contract added on the DAK Shell cross-platform feature branch; runtime adapter acceptance remains tied to the evidence listed below.

## Contribution

**Role:** release-evidence-and-merge-policy.

**Surface:** DAK Shell release gate evidence and guarded GitHub publishing.

## Exposed capability scope

- PR review/check evidence aggregation
- Release asset inventory and SHA-256 verification review
- Reconciled release status reporting

**Platform scope:** GitHub-hosted CI.

**Authority model:** GitHub actions only through explicit repo adapter and existing branch protections.

## Verification commands

```sh
make fleet-audit
make test-ecosystem-audit
```

## Explicit non-goals

- Never bypass required reviews or checks
- An accepted release/auto-merge request is not reported as completion
- No GitHub credentials stored in Android launcher

## Integration rule

DAK Shell consumes only a versioned public contract and a host adapter that has passed its own tests. This document does not claim that an unfinished adapter, platform port, runtime integration or release artifact already exists. Update this contract together with implementation and test evidence when the exposed scope changes.