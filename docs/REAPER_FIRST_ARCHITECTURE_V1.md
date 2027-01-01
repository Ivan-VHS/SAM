# Reaper-only architecture — SAM

**Status:** MIGRATION_IN_PROGRESS  
**Canonical implementation language:** Reaper (.rpr)  
**Executable adoption contract:** [reaper/portfolio_adoption_v1.rpr](../reaper/portfolio_adoption_v1.rpr)  
**Executable profile test:** [reaper/tests/portfolio_adoption_v1_tests.rpr](../reaper/tests/portfolio_adoption_v1_tests.rpr)

## Project responsibility

Merge eligibility, evidence policy, dependency/queue planning, audit receipts, reconciliation and authenticated GitHub action admission.

All product behavior, domain rules, application policy, validators, orchestration, generators, developer tools, tests and release logic must be implemented in Reaper. Reaper is the only implementation language for this repository.

## Legacy implementation blockers

The migration inventory identifies the following existing implementation surfaces for replacement:

- C#/.NET host and business-rule implementations
- foreign-language GitHub transport and orchestration helpers
- desktop/control-center application logic implemented outside Reaper

These are migration blockers, not permitted target architecture. Do not remove a legacy component until its Reaper replacement is executable and differential conformance evidence passes.

## Permitted external contracts

The only non-Reaper boundaries are documented platform or interoperability contracts:

- GitHub REST/GraphQL and webhook wire contracts over HTTPS
- OAuth/OIDC token and authentication protocol interfaces
- OS process, clock, filesystem and cryptographic ABI

The interface description may be external; all adapter logic, validation, effect policy, resource bounds, error mapping, retries, lifecycle and product decisions remain Reaper-authored. No native-language shim is permitted.

## Migration acceptance

1. Inventory every tracked implementation, workflow, generated source, package entry point and test.
2. Reimplement actual behavior in Reaper; preserve domain-specific ordering, numeric, concurrency, failure and recovery semantics.
3. Connect required OS or protocol functions only through versioned binary/protocol contracts and Reaper-authored adapters.
4. Add positive, negative, boundary, malformed-input, deterministic-replay and resource-limit fixtures.
5. Compare observable results against the existing implementation before retiring it.
6. Replace build, test, packaging, installation and release logic with Reaper-owned tooling; remove CMake and foreign-language dependencies.
7. Verify a clean checkout using the signed Reaper stage-0 bootstrap and deterministic self-rebuild.

A profile, wrapper or renamed source file is not proof of migration. This repository remains **MIGRATION_IN_PROGRESS** until all target paths and acceptance gates have executable evidence.
