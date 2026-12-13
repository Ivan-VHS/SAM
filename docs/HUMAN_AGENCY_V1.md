# Human Agency — SAM Policy and Planning Layer

The standalone Go package in `agency/` adds reversible planning and explainability without replacing SAM's canonical Reaper policy or its GitHub adapter.

## Implemented

- Versioned workspace history, preview, restore and integrity-checked open export.
- Deterministic shared review values and explanations with evidence source IDs.
- Fail-closed queue decision reasons for PR state, title, checks, approvals, review threads, auto-merge intent, blocking labels and repository-policy availability.
- Action chains with declared input/output contracts and capability scope.
- Proposals for irreversible operations; explicit human confirmation required.
- Privacy ledger and erasure, scoped/expiring context, attention budget and extension allowlist.

## Verify

```sh
cd agency
go test ./...
```

## Boundaries

The package is a local policy/planning library and never calls GitHub. The existing adapter remains the only network-side-effect surface and requests GitHub auto-merge rather than performing immediate merges. The PR gate must still obtain fresh checks, reviews, review-thread resolution and repository rules from the GitHub adapter; missing information is a block, not permission.
