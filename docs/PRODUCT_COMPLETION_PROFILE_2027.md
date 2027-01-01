# SAM — Product Completion Profile (2027)

**Product boundary:** Local policy-first control plane for guarded GitHub pull-request auto-merge. Reaper remains the canonical readable policy owner; SAM owns eligibility, queue planning, idempotent actuation, audit receipts and remote-state reconciliation.

## Primary toolchain
- Application contracts: Reaper policy source plus the versioned SAM execution contracts.
- Managed application components: use the repository's existing .NET projects; target .NET 10 LTS for durable production and test .NET 11 STS as a forward-compatibility lane where supported.
- .NET quality: dotnet format, SDK analyzers, xUnit/NUnit, Coverlet, locked restore and dotnet list package --vulnerable.
- Delivery automation: GitHub Actions, GitHub App installation tokens with least-privilege permissions, CodeQL and OpenSSF Scorecard.
- Keep any TypeScript/UI stack pinned to Node.js Active LTS 26; don't add a second actuator or bypass branch protection.

## Release gates
1. Prove policy conformance between Reaper and contracts/merge_gate.v1.json.
2. Test missing/stale reviews, missing checks, draft PRs, conflicts, closed PRs and ambiguous remote states as fail-closed cases.
3. Prove idempotency under duplicate delivery, retries, timeouts and partial API failures.
4. Verify the actuator requests auto-merge only; never treat request acceptance as a completed merge.
5. Require remote reconciliation before any success receipt; retain immutable audit evidence and trace IDs.
6. Test token scopes and negative permissions; no broad user token or repository-admin privilege in the runtime path.
7. Exercise the CLI and Control Center against a safe test repository and verify the same policy decisions.

## Acceptance evidence
Record exact PR/check evidence, actor permissions, decision receipt, reconciliation result, app version and artifact digest. Never report a merge as complete until GitHub confirms it.
