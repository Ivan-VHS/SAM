# Reaper-mandated execution authority v1 — SAM

**Status:** policy adopted; foreign runtime dispatch remains blocked until independently qualified.  
**Canonical control language:** Reaper (.rpr)  
**Executable policy:** [reaper/mandatory_execution_policy_v1.rpr](../reaper/mandatory_execution_policy_v1.rpr)  
**Executable tests:** [reaper/tests/mandatory_execution_policy_v1_tests.rpr](../reaper/tests/mandatory_execution_policy_v1_tests.rpr)

## Decision

Reaper is the sole admission, policy and dispatch authority for executable language layers in this repository. A language-specific compiler or runtime is not an independent authority to run application logic, scripts, plugins or child programs. Foreign code may execute only through a Reaper-dispatched, versioned adapter after every gate passes. A direct interpreter, shell, foreign CLI or child-process launch that bypasses Reaper is denied.

This is a default-deny policy, not a claim that the universal Reaper dispatcher or all language adapters are already implemented. The current foreign dispatch status is NOT_QUALIFIED; keep foreign execution blocked until a real Reaper dispatch path and its tests pass. Do not fall back to a raw interpreter or shell to make a workflow green.

## Responsibilities

- **Reaper:** source of truth for application/domain rules, validation, execution admission, orchestration, tool policy and cross-language dispatch.
- **Language adapter:** a versioned, qualified bridge for one declared language and target. It must preserve semantics and source mapping; catalog presence alone is not support.
- **Native boundary:** C#/.NET contract host and authenticated GitHub transport. Native mechanisms remain allowed only through a declared versioned ABI, Reaper admission, a reviewed adapter, conformance evidence, explicit capabilities and resource limits. They do not own parallel product policy.
- **Data and interchange formats:** JSON, YAML, Markdown, HTML, CSS, SQL, Dockerfile and similar formats remain formats/data. Reaper owns applicable parsing, query contracts, validation, generation and transformation.

The Reaper-owned role in this repository is **merge eligibility, evidence policy, queue planning, audit receipts and GitHub action admission**.

## Admission requirements

A foreign source request is executable only when a Reaper dispatcher, bounded frontend, semantic mapping, typed IR verification, qualified backend, preserved source maps, positive/negative/malformed/boundary/differential conformance, a Reaper capability grant, enforced CPU/memory/time/output/process limits and explicit operator approval are all present.

Native boundary calls require Reaper admission, a versioned ABI, a reviewed adapter, conformance evidence, a capability grant and bounded resources.

Unsupported syntax, unknown languages, absent evidence, missing adapters, capability denial or runtime mismatch must fail closed. Legacy code may remain as a differential oracle until behavior parity is demonstrated; do not delete or rename it mechanically.

## Implementation and verification

CI checks the .rpr policy module and runs the positive and negative contract tests through the pinned Reaper reference host. This validates the policy contract; it does not certify foreign-language execution, native backend parity or a Python-free Reaper bootstrap.

    python -m reaper --check reaper/mandatory_execution_policy_v1.rpr
    python -m reaper reaper/tests/mandatory_execution_policy_v1_tests.rpr

## Completion rule

Migration remains IN_PROGRESS until each used language/adapter has a source inventory, semantic bridge, backend, differential fixtures, bounded execution evidence and a working Reaper dispatch route. Global defaults remain deny.
