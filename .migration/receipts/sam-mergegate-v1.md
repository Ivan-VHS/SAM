# SAM merge-gate migration receipt v1

**Status:** PARTIAL — a Reaper policy implementation and source-level fixtures are added.
**Target:** `policy/reaper_mergegate.rpr`
**Compatibility reference retained:** `cmd/mq-orchestrator/internal/mergegate/gate.go`
**Legacy tests retained:** `cmd/mq-orchestrator/internal/mergegate/gate_test.go`

## Ported decision contract

The Reaper module accepts a fixed 11-field pull-request snapshot and returns a pure eligibility decision. It fails closed for malformed records, closed/draft pull requests, absent or unsuccessful checks, unresolved review threads, insufficient human approvals, missing auto-merge intent, blocking labels, and non-conventional titles. It does not call GitHub and cannot merge or force-push.

The source-level test fixture covers each principal denial and accepted/rejected Conventional Commit title examples. The existing Go code and tests remain the compatibility reference.

## Known parity gap

- Go uses Unicode-aware `unicode.IsSpace` and `unicode.IsControl` for Conventional Commit scopes. This first Reaper slice intentionally accepts a conservative ASCII scope alphabet and is therefore narrower.
- The Go host model stores repository and identifier fields separately; this Reaper record uses a stable PR identifier and the required decision fields only.
- Reaper currently exposes integers and floats through the same `number` kind. The gate checks whole-valued approvals, but cannot yet distinguish an integer-valued float from Go's integer approval count.
- The Reaper fixture has not been executed in this migration run. No differential test against Go has been run.
- No consumer has been switched from the Go gate to this Reaper module, and no Go source was removed.

## Retirement gate

Do not remove or bypass the Go gate until Unicode behavior or an explicitly versioned stricter title contract is agreed, the Reaper runner executes these fixtures in CI, differential cases cover all Go behavior, the SAM queue consumes the Reaper result, and a clean build proves the compatibility path is no longer required.

The Reaper decision is eligibility-only. The existing permissioned GitHub host adapter remains responsible for requesting auto-merge; GitHub's own repository rules remain authoritative for the eventual merge.
