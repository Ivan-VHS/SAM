# Reaper-first architecture — SAM

**Status:** MIGRATION_IN_PROGRESS  
**Canonical language:** Reaper (`.rpr`)  
**Machine-readable contract:** [`reaper/portfolio_adoption_v1.rpr`](../reaper/portfolio_adoption_v1.rpr)  
**Executable contract test:** [`reaper/tests/portfolio_adoption_v1_tests.rpr`](../reaper/tests/portfolio_adoption_v1_tests.rpr)

## Ownership

Reaper is the source of truth for merge eligibility, evidence policy, queue planning, audit receipts, reconciliation and GitHub action admission. Product behavior, domain rules, workflow orchestration, application policy, validation, first-party tests, generators and repository automation must be authored in Reaper and exposed through stable `.rpr` modules.

Current Reaper-owned surfaces include:

- `reaper/**/*.rpr`
- `cmd/mq-orchestrator/*.rpr`
- `dashboard/*.rpr`

## Native boundary

The following native components remain legitimate implementation boundaries:

- C#/.NET contract and host adapters
- Control Center presentation and authenticated GitHub transport

Reaper decides whether an operation is admissible; the host adapter performs remote GitHub effects and must reconcile the actual remote state.

Native code must not become a parallel source of product policy. Each native provider must expose an explicit, versioned interface; Reaper owns admission, orchestration and observable behavior contracts. No implicit native library loading or unreviewed side effects are permitted.

## Python retirement policy

Python is not an accepted target dependency for the production runtime, first-party developer tools, repository automation, tests, installers or release path. Existing Python-labelled code, metadata, CI steps and generated files are legacy migration surfaces, not a second architecture.

Migrate behavior rather than mechanically translating syntax. Keep an old implementation only as a temporary differential oracle while the Reaper/native replacement is tested. Remove it only when positive, negative, boundary, failure-recovery and compatibility fixtures pass on the replacement.

**Important runtime qualification:** this policy is the target architecture, not a false completion claim. The Reaper project itself still has a transitional compatibility host and a partially implemented native/self-hosted backend. A Python-absent production claim is allowed only after the complete native bootstrap and all dependent toolchain gates pass on a clean host.

## Required acceptance gates

1. Every product feature has a canonical Reaper source module and an explicit owning repository path.
2. Every native boundary has a versioned ABI, capability contract and Reaper adapter.
3. Golden fixtures compare Reaper behavior with every retained native provider.
4. First-party tools, validators, generators and tests are Reaper programs, not Python launch wrappers.
5. Clean build, install, execution, test and release paths succeed without Python.
6. The Reaper bootstrap builds and verifies itself without a Python interpreter.
7. Legacy files and metadata are retired only after all callers have migrated and parity evidence is recorded.

## Local contract check

Run with an installed Reaper CLI/runtime:

```sh
reaper --check reaper/portfolio_adoption_v1.rpr
reaper reaper/tests/portfolio_adoption_v1_tests.rpr
```

A passing profile test proves the repository's Reaper-first policy is present and internally consistent. It does not, by itself, prove that every legacy implementation or host dependency has already been removed.


## Mandatory foreign-language execution

The default-deny execution authority is defined by [Reaper-mandated execution authority v1](REAPER_MANDATORY_EXECUTION_V1.md) and enforced by its Reaper source contract and CI workflow. Do not enable a foreign runtime until its Reaper dispatcher, adapter, semantic and resource gates pass.
