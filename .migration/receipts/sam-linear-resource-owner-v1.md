# SAM linear resource owner migration receipt v1

**Status:** PARTIAL — owner and borrow state transitions are represented as a Reaper policy.
**Target:** `policy/linear_resource_owner.rpr`
**Compatibility source retained:** `neuro/resource_safety.py`

## Ported

- Resource-kind/right validation and positive generation/owner identities.
- Shared/exclusive lease admission rules.
- Owner reads/writes/move/release permissions and borrow conflicts.
- Lease read/write/close lifecycle and stale generation checks.
- Move invalidates the old owner while preserving payload and generation.
- Release invalidates the owner, clears its identity and advances generation.

## Explicitly not ported here

The Python implementation also supplies thread-safe `RLock` synchronization, capability-token issuance, atomic batch authorization and quota consumption, dynamic-call registry/signature/result validation, and effect-operation enforcement. This Reaper module does not replace those components. State maps are immutable transition values; a host adapter must serialize/commit them atomically to preserve race-free semantics.

## Parity gaps and retirement gate

- Python object references enforce shared-state lifetime directly; this Reaper policy returns transition maps that the caller must persist correctly.
- The Python lock protocol and capability authority/quota behavior require a separate qualified host concurrency/effect adapter.
- Reaper's numeric kind does not distinguish integer-valued floats from integers; IDs are validated as whole-valued numbers.
- Reaper tests are authored but not confirmed running in CI, and no differential execution has been performed.

Do not remove `neuro/resource_safety.py` or route untrusted host effects through this module until atomic state persistence, race tests, capability scope/expiry/quota checks, dynamic-call signatures, and effect-provider authorization have been proven. This is a state-policy port, not a replacement for the SAM security runtime.
