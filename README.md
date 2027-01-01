<!-- SAM README · English · top-tier repository identity v1 -->
<!-- SAM / editorial README identity 2027 -->
<div align="center">
<h1>SAM — GitHub Delivery Control Center</h1>
<p><strong>A policy-first control plane for pull-request evidence, merge queues and guarded auto-merge.</strong></p>
<p><a href="README.md">English</a> · <a href="README.uk.md">Українська</a> · <a href="README.ru.md">Русский</a> · <a href="README.zh-CN.md">简体中文</a></p>

<img src="docs/readme-assets/identity-hero.svg" alt="SAM delivery-control identity" width="100%" />
</div>

## Overview

SAM brings a local Control Center and CLI onto one shared policy, queue-planning, audit and reconciliation core. It evaluates whether a pull request has the required evidence, records the decision and checks remote GitHub state after an action. The goal is predictable delivery with an auditable trail, not a shortcut around repository rules.

## Delivery capabilities

- Fail-closed eligibility: require current review and status-check evidence before a pull request is eligible.
- Queue planning: organize eligible pull requests into reviewable merge-queue plans.
- Decision receipts: preserve idempotent decisions and evidence for later inspection.
- Guarded auto-merge: request GitHub auto-merge through one controlled actuator.
- Remote reconciliation: distinguish an accepted request from a pull request that is actually merged.
- Shared policy core: keep the local Control Center and CLI on the same decision path.
- Repository operations consume documented policy contracts and the productivity-action catalogue.

## Decision and reconciliation flow

```text
Collect pull-request state → verify required evidence → evaluate policy → plan queue → request the permitted action → reconcile remote state.
```

## Quick start

```bash
reaper reaper/application_core.rpr
reaper cmd/mq-orchestrator/console_shell.rpr
make fleet-audit
make test-ecosystem-audit
```

## Safety and authority

SAM does not bypass branch protection, required reviews or status checks. An accepted auto-merge request is not reported as a completed merge; the remote pull-request state must be reconciled before the final outcome is recorded.

## Architecture ownership

Reaper decides whether an operation is admissible and records policy evidence. The host adapter performs remote GitHub effects and must reconcile the actual remote state before reporting completion.

## Documentation

- [Architecture](docs/ARCHITECTURE.md)
- [Merge-gate contract](config/contracts/merge_gate.v1.json)
- [Control Center](docs/control-center/)
- [Reaper application core](src/reaper/application_core.rpr)
- [Reaper command shell](src/cmd/mq-orchestrator/console_shell.rpr)
- [133 productivity actions](docs/SAM_PRODUCTIVITY_ACTIONS_133.md)
- [Capability Forge catalogue](docs/CAPABILITY_FORGE_6448.md)
- [Contributing](docs/CONTRIBUTING.md)
- [License](LICENSE)

## Audit and verification

Run the audit and ecosystem verification targets shown above. Remote completion must always be based on a reconciled GitHub state, not only on an accepted API request.

## Contributing and license

Contributions should follow [CONTRIBUTING.md](docs/CONTRIBUTING.md). Licensing terms are in [LICENSE](LICENSE).

---

<sub>Maintained by [Ivan-VHS](https://github.com/Ivan-VHS). Repository protection and required evidence remain authoritative.</sub>

## Visual identity and evidence

The cover is a brand asset, not a control-center screenshot. Workflow diagrams illustrate policy flow and are not proof that a particular GitHub action completed. A real product capture must come from a named build and must not expose credentials, private repository data or live access tokens. Delivery claims remain anchored to reconciled GitHub state, pull-request head SHA and required checks.

<details>
<summary>Expanded engineering field guide · 2027</summary>

## Extended engineering field guide

This appendix is a maintainer reference for **SAM**. It expands the project-specific contract above; it does not claim that a planned feature already exists. A capability is current only when its implementation, tests and documentation agree. Treat every statement as a claim that must be traceable to code, configuration, a reproducible command or a captured result.

### How to read status

Use precise language. **Implemented** means code exists on the default branch; **verified** means the named check passed on the stated revision and environment; **experimental** means behavior or compatibility is still bounded; **planned** means no implementation claim is made. A passing host test is not proof of a freestanding target, a graphical session or a production deployment. State the exact lane that was checked.

### Architecture and ownership

Give every responsibility one primary owner. Keep policy, orchestration, domain rules, native execution, adapters and presentation separate where their trust or lifecycle differs. Public boundaries need a version, an input contract, an output contract, an error model and a compatibility rule. Cross-module calls must not quietly bypass the documented owner. When a boundary changes, update its consumer contract and its verification at the same time.

### Inputs, data and state

Treat files, network responses, user input, manifests and external tool output as untrusted until parsed and validated. Validate type, encoding, size, depth, numeric range and path semantics before performing side effects. Give persistent formats explicit versions. State transitions must be named and reviewable; describe what happens on restart, interruption, duplicate requests, partial writes and concurrent access. Prefer atomic updates and bounded recovery over silent repair.

### Failure behavior

Errors are part of the product contract. Give stable diagnostics to failures that users or automation need to recognize. Preserve the original cause, identify the affected resource and tell the operator the safe next action. Do not convert an unknown error into success, do not swallow failed cleanup, and do not retry a non-idempotent operation without a request identity or equivalent guard. A cancelled task must stop producing side effects after cancellation is acknowledged.

### Security and privacy

Use least privilege. Separate inspection from mutation, preview from execution, and a validated plan from permission to perform it. Destructive or remote actions require an explicit authorization path. Bound archives, parsers, decompression, recursion, output volume, time and memory. Never commit tokens, private keys, personal data or unredacted local paths. Logging should be useful without copying secrets or private payloads into long-lived records. Document what stays local and what crosses a process or network boundary.

### Reproducibility and evidence

A reproducible result names the source revision, build configuration, toolchain, platform, relevant inputs, parameters and command. For randomized or simulation workflows, record the seed and the clock model. For benchmarks, record the host and avoid universal rankings from one run. For release artifacts, retain checksums, manifests and provenance. A screenshot is evidence only when it is captured from a named running build and can be tied to its revision and environment; a diagram or concept render must be labelled as such.

### Performance and resource discipline

Set explicit budgets for memory, CPU, I/O, latency, startup time and retained data. Every unbounded loop, queue, cache, archive and recursive traversal needs a limit or a justified streaming strategy. Measure before optimizing, keep workloads stable, and compare like-for-like builds. Report warm-up, variance and the measurement environment. A fast microbenchmark does not prove application responsiveness, and a successful build does not prove runtime performance.

### Compatibility and integration

List the supported operating systems, architectures, compilers, runtimes and external tools. Distinguish required dependencies from optional integrations. Version contracts and define migration behavior before changing persistent formats or public interfaces. A compatibility adapter must reject unsupported inputs clearly; it must not silently reinterpret them. If a provider is optional, the core path should remain understandable and testable without it.

### Verification strategy

Use the narrowest test that can prove a claim, then add broader evidence where integration risk requires it. Unit tests check local rules; contract tests check boundaries; integration tests check real adapters; acceptance tests check user-visible outcomes; regression tests preserve previously fixed behavior. Static analysis, fuzzing, sanitizers and runtime tests answer different questions. Name each command and its scope. Never describe a partial suite as the complete project test suite.

### Interface quality and accessibility

A finished interface covers more than its default screen. Specify loading, empty, error, disabled, success, interrupted and permission-denied states. Preserve keyboard access, visible focus, readable contrast, meaningful labels, scalable layout and localization. Do not use decoration as a substitute for hierarchy. Screenshots should show a real state with enough context to understand the task; they must not hide errors, exaggerate capabilities or use fabricated telemetry.

### Release and change discipline

A release candidate needs a version, a change summary, a build recipe, tests, artifact inventory, checksums and known limitations. Keep signing separate from building; signing secrets belong only in the release environment. Record whether optional credentials or integrations were skipped. For a migration, describe the old format, the new format, the rollback path and the compatibility window. Do not label an artifact stable merely because it was uploaded.

### Review and contribution

Make changes small enough to review, but complete enough to prove. A pull request should explain the user or maintainer problem, the chosen boundary, compatibility impact, risk, tests and evidence. Update documentation with behavior changes. Keep generated files reproducible and explain their source. Remove obsolete examples only after references and consumers are migrated. Reviewers should be able to trace each important claim to a changed file or an executed check.

### Documentation and maintenance

Treat documentation as an interface. Use stable headings, working relative links, explicit prerequisites and commands that start from a stated directory. Mark platform-specific steps. Separate current behavior from proposals and historical notes. When a command fails, give the likely cause and the next diagnostic step rather than promising a universal fix. Keep the README focused on orientation; link to deeper guides for exhaustive detail.

### Visual evidence policy

Brand covers are identity artwork. Architecture illustrations are diagrams. Interface concepts are prototypes. Only a captured application frame from a real build is a screenshot. Keep these categories separate in filenames, alt text and captions. A published capture should note application version, commit, OS, rendering or media backend, sample data and capture date. Do not publish secrets, private customer data or a fabricated state.

### Maintainer hand-off

A new maintainer should be able to find the canonical entry point, run the smallest meaningful check, locate the architecture map, understand the security boundary, reproduce a reported failure and identify the next safe change. If any of these steps depends on private knowledge, add the missing explanation or a script that makes the operation repeatable. A project is not maintainable merely because its code compiles on one developer machine.

### Operating principle

Prefer explicit contracts over folklore, measurements over adjectives, evidence over confidence and recoverable behavior over hidden magic. Keep the repository honest: implemented work is described as implemented, uncertain work is labelled as uncertain, and missing evidence is recorded as missing. This field guide is a quality standard for ongoing work, not a certificate that every item is already satisfied.

### Control catalogue


#### 01. Mission and non-goals

Define the owner, accepted inputs, produced outputs, supported states and explicit non-goals. Keep the contract beside the implementation and link a test that checks it.

#### 02. Capability maturity

Validate untrusted input before side effects. Apply size, time, path and permission bounds; require explicit authorization for destructive or remote actions; fail closed when authority is missing.

#### 03. Source of truth

Name the observable acceptance signal and keep its test deterministic. Record the command, environment and outcome; a green unit test does not certify a different integration or release lane.

#### 04. Module ownership

Specify state transitions, idempotency, concurrency, cancellation and recovery. Never infer completion from a request being accepted; reconcile the final state with the authoritative source.

#### 05. Public API

Set a measurable budget and name the measurement environment. Avoid unbounded queues, caches and recursion; report variance and compare only equivalent builds and workloads.

#### 06. Internal API

List supported platforms, toolchains and versions. Define compatibility, migration and deprecation rules; label experimental paths separately from stable behavior.

#### 07. Data model

Define the owner, accepted inputs, produced outputs, supported states and explicit non-goals. Keep the contract beside the implementation and link a test that checks it.

#### 08. Schema versioning

Validate untrusted input before side effects. Apply size, time, path and permission bounds; require explicit authorization for destructive or remote actions; fail closed when authority is missing.

#### 09. Serialization format

Name the observable acceptance signal and keep its test deterministic. Record the command, environment and outcome; a green unit test does not certify a different integration or release lane.

#### 10. Input parsing

Specify state transitions, idempotency, concurrency, cancellation and recovery. Never infer completion from a request being accepted; reconcile the final state with the authoritative source.

#### 11. Input validation

Set a measurable budget and name the measurement environment. Avoid unbounded queues, caches and recursion; report variance and compare only equivalent builds and workloads.

#### 12. Default values

List supported platforms, toolchains and versions. Define compatibility, migration and deprecation rules; label experimental paths separately from stable behavior.

#### 13. Resource limits

Define the owner, accepted inputs, produced outputs, supported states and explicit non-goals. Keep the contract beside the implementation and link a test that checks it.

#### 14. Numeric bounds

Validate untrusted input before side effects. Apply size, time, path and permission bounds; require explicit authorization for destructive or remote actions; fail closed when authority is missing.

#### 15. Filesystem paths

Name the observable acceptance signal and keep its test deterministic. Record the command, environment and outcome; a green unit test does not certify a different integration or release lane.

#### 16. Permission model

Specify state transitions, idempotency, concurrency, cancellation and recovery. Never infer completion from a request being accepted; reconcile the final state with the authoritative source.

#### 17. State machine

Set a measurable budget and name the measurement environment. Avoid unbounded queues, caches and recursion; report variance and compare only equivalent builds and workloads.

#### 18. Lifecycle transitions

List supported platforms, toolchains and versions. Define compatibility, migration and deprecation rules; label experimental paths separately from stable behavior.

#### 19. Concurrency

Define the owner, accepted inputs, produced outputs, supported states and explicit non-goals. Keep the contract beside the implementation and link a test that checks it.

#### 20. Locking strategy

Validate untrusted input before side effects. Apply size, time, path and permission bounds; require explicit authorization for destructive or remote actions; fail closed when authority is missing.

#### 21. Cancellation

Name the observable acceptance signal and keep its test deterministic. Record the command, environment and outcome; a green unit test does not certify a different integration or release lane.

#### 22. Retry policy

Specify state transitions, idempotency, concurrency, cancellation and recovery. Never infer completion from a request being accepted; reconcile the final state with the authoritative source.

#### 23. Deadlines and timeouts

Set a measurable budget and name the measurement environment. Avoid unbounded queues, caches and recursion; report variance and compare only equivalent builds and workloads.

#### 24. Deterministic ordering

List supported platforms, toolchains and versions. Define compatibility, migration and deprecation rules; label experimental paths separately from stable behavior.

#### 25. Seed management

Define the owner, accepted inputs, produced outputs, supported states and explicit non-goals. Keep the contract beside the implementation and link a test that checks it.

#### 26. Clock sources

Validate untrusted input before side effects. Apply size, time, path and permission bounds; require explicit authorization for destructive or remote actions; fail closed when authority is missing.

#### 27. Randomness

Name the observable acceptance signal and keep its test deterministic. Record the command, environment and outcome; a green unit test does not certify a different integration or release lane.

#### 28. Persistence

Specify state transitions, idempotency, concurrency, cancellation and recovery. Never infer completion from a request being accepted; reconcile the final state with the authoritative source.

#### 29. Atomic writes

Set a measurable budget and name the measurement environment. Avoid unbounded queues, caches and recursion; report variance and compare only equivalent builds and workloads.

#### 30. Recovery

List supported platforms, toolchains and versions. Define compatibility, migration and deprecation rules; label experimental paths separately from stable behavior.

#### 31. Rollback

Define the owner, accepted inputs, produced outputs, supported states and explicit non-goals. Keep the contract beside the implementation and link a test that checks it.

#### 32. Error taxonomy

Validate untrusted input before side effects. Apply size, time, path and permission bounds; require explicit authorization for destructive or remote actions; fail closed when authority is missing.

#### 33. Diagnostic codes

Name the observable acceptance signal and keep its test deterministic. Record the command, environment and outcome; a green unit test does not certify a different integration or release lane.

#### 34. Logging policy

Specify state transitions, idempotency, concurrency, cancellation and recovery. Never infer completion from a request being accepted; reconcile the final state with the authoritative source.

#### 35. Privacy boundaries

Set a measurable budget and name the measurement environment. Avoid unbounded queues, caches and recursion; report variance and compare only equivalent builds and workloads.

#### 36. Secret handling

List supported platforms, toolchains and versions. Define compatibility, migration and deprecation rules; label experimental paths separately from stable behavior.

#### 37. Least privilege

Define the owner, accepted inputs, produced outputs, supported states and explicit non-goals

</details>

---

> 证据先行，合并有度。


<div align="center">
<img src="docs/uiux/hero.svg" alt="SAM delivery control center visual" width="100%" />
<img src="src/ui/sam-control-room-radar.svg" alt="SAM merge queue and evidence radar" width="100%" />
</div>

<sub>Control-plane and workflow visuals. They describe policy and evidence flow; they are not screenshots of a running desktop application.</sub>


## undefined

This engineering guide defines the operating discipline for this repository. Every capability is described through its owner, contract, state, failure mode and verification path. It distinguishes implementation from proposal, local preview from release evidence, and accepted requests from confirmed outcomes.

### Product boundary

Keep product-domain rules, host responsibilities, native mechanisms, external services and generated artifacts separate. The repository is the authority for its own domain. An integration may delegate execution, but it must not silently redefine ownership or bypass domain validation.

### Canonical information

Use one versioned definition for each public contract. Generated files identify their source and regeneration process. Resolve conflicting documentation by locating the authoritative schema, source module or policy, then update dependent material. Never make a visual preview the source of product truth.

### Input discipline

Treat external data as untrusted. Validate types, ranges, encodings, identifiers, paths, file sizes, record counts and required fields. Make defaults explicit. Reject ambiguous or malformed inputs before state changes, and include enough context in diagnostics to help repair them safely.

### State and transaction model

Separate proposed, accepted, executing, completed and failed states. A request accepted by an API is not proof that the remote operation completed. Give mutable state one owner, define its lifetime, and make retries idempotent where the domain permits.

### Determinism and provenance

Record the source revision, configuration, runtime, platform, relevant options and deterministic seed. Keep external or hardware-dependent observations labelled with their conditions. Preserve provenance for screenshots, generated files, manifests, test fixtures and release artifacts.

### Failure handling

Errors need stable identifiers, precise stage information and a safe recovery path. Preserve partial results and state whether a mutation occurred. Never suppress a failure, silently downgrade a required check or claim success based only on an intermediate response.

### Security and least privilege

Authorize state-changing actions explicitly. Keep inspection separate from mutation, use narrow permissions, validate every target and bound resource usage. Do not execute imported content as part of inspection. Redact secrets and treat hashes as byte identity rather than publisher attestation.

### Performance and resource limits

Use bounded memory, queue sizes, timeouts, retries and output. Measure actual workloads and name the platform. Avoid hidden background execution. Cache only data with explicit freshness rules, and make invalidation visible.

### Testing and observability

Test normal, empty, malformed, boundary, stale, repeated, interrupted and partially completed cases. Keep unit, integration, host and platform checks distinct. Structured diagnostics, audit records and test output should make the result reproducible without exposing secrets.

### Compatibility and release

Version public schemas, formats and ABI. Define migration and fallback behavior. Verify packaged contents, checksums and manifests after build. Claim portability, signing or production readiness only after their dedicated checks pass.

### Documentation, accessibility and visual proof

Document exact setup commands, versions, limitations and evidence links. Interactive surfaces need keyboard access, readable contrast and complete loading, empty, error and success states. A screenshot is a capture of a running product at a known revision; architecture diagrams and concept art are labelled separately.

### Project flow

collect pull-request state → verify required review and check evidence → evaluate fail-closed policy → prepare a reviewable merge queue → request the permitted action → reconcile the remote outcome. This path models responsibility and evidence; it does not claim that every optional stage is enabled in every build. Verify exact commands, targets, prerequisites and platform notes before treating a stage as available.

### Operational checklist

Keep the following checks visible for this project:

- **01 · Configuration — pull-request identity.** Validate pull-request identity: its input, owner, output and failure boundary; record the revision and runtime environment, and preserve a reproducible result.
- **02 · Input bounds — head SHA freshness.** Validate head SHA freshness: its input, owner, output and failure boundary; record the revision and runtime environment, and preserve a reproducible result.
- **03 · Output contract — base branch freshness.** Validate base branch freshness: its input, owner, output and failure boundary; record the revision and runtime environment, and preserve a reproducible result.
- **04 · Ownership — required reviewers.** Validate required reviewers: its input, owner, output and failure boundary; record the revision and runtime environment, and preserve a reproducible result.
- **05 · State transition — review dismissal.** Validate review dismissal: its input, owner, output and failure boundary; record the revision and runtime environment, and preserve a reproducible result.
- **06 · Idempotency — required status checks.** Validate required status checks: its input, owner, output and failure boundary; record the revision and runtime environment, and preserve a reproducible result.
- **07 · Retry policy — check suite provenance.** Validate check suite provenance: its input, owner, output and failure boundary; record the revision and runtime environment, and preserve a reproducible result.
- **08 · Resource budget — branch protection.** Validate branch protection: its input, owner, output and failure boundary; record the revision and runtime environment, and preserve a reproducible result.
- **09 · Path handling — ruleset evaluation.** Validate ruleset evaluation: its input, owner, output and failure boundary; record the revision and runtime environment, and preserve a reproducible result.
- **10 · Encoding — fail-closed decision.** Validate fail-closed decision: its input, owner, output and failure boundary; record the revision and runtime environment, and preserve a reproducible result.
- **11 · Versioning — missing evidence.** Validate missing evidence: its input, owner, output and failure boundary; record the revision and runtime environment, and preserve a reproducible result.
- **12 · Compatibility — stale evidence.** Validate stale evidence: its input, owner, output and failure boundary; record the revision and runtime environment, and preserve a reproducible result.
- **13 · Deterministic mode — queue eligibility.** Validate queue eligibility: its input, owner, output and failure boundary; record the revision and runtime environment, and preserve a reproducible result.
- **14 · Environment — dependency ordering.** Validate dependency ordering: its input, owner, output and failure boundary; record the revision and runtime environment, and preserve a reproducible result.
- **15 · Diagnostics — merge conflict.** Validate merge conflict: its input, owner, output and failure boundary; record the revision and runtime environment, and preserve a reproducible result.
- **16 · Logging — update-branch result.** Validate update-branch result: its input, owner, output and failure boundary; record the revision and runtime environment, and preserve a reproducible result.
- **17 · Privacy — auto-merge request.** Validate auto-merge request: its input, owner, output and failure boundary; record the revision and runtime environment, and preserve a reproducible result.
- **18 · Authorization — merge queue entry.** Validate merge queue entry: its input, owner, output and failure boundary; record the revision and runtime environment, and preserve a reproducible result.
- **19 · Dependency health — remote mutation.** Validate remote mutation: its input, owner, output and failure boundary; record the revision and runtime environment, and preserve a reproducible result.
- **20 · Test isolation — API acceptance.** Validate API acceptance: its input, owner, output and failure boundary; record the revision and runtime environment, and preserve a reproducible result.
- **21 · Fixture quality — merge completion.** Validate merge completion: its input, owner, output and failure boundary; record the revision and runtime environment, and preserve a reproducible result.
- **22 · Failure recovery — reconciliation receipt.** Validate reconciliation receipt: its input, owner, output and failure boundary; record the revision and runtime environment, and preserve a reproducible result.
- **23 · Partial results — idempotency key.** Validate idempotency key: its input, owner, output and failure boundary; record the revision and runtime environment, and preserve a reproducible result.
- **24 · Performance baseline — retry safety.** Validate retry safety: its input, owner, output and failure boundary; record the revision and runtime environment, and preserve a reproducible result.
- **25 · Accessibility — rate limit.** Validate rate limit: its input, owner, output and failure boundary; record the revision and runtime environment, and preserve a reproducible result.
- **26 · Localization — pagination.** Validate pagination: its input, owner, output and failure boundary; record the revision and runtime environment, and preserve a reproducible result.
- **27 · Screenshot provenance — permission boundary.** Validate permission boundary: its input, owner, output and failure boundary; record the revision and runtime environment, and preserve a reproducible result.
- **28 · Release manifest — token scope.** Validate token scope: its input, owner, output and failure boundary; record the revision and runtime environment, and preserve a reproducible result.
- **29 · Change review — repository allowlist.** Validate repository allowlist: its input, owner, output and failure boundary; record the revision and runtime environment, and preserve a reproducible result.
- **30 · Known limitations — organization policy.** Validate organization policy: its input, owner, output and failure boundary; record the revision and runtime environment, and preserve a reproducible result.
- **31 · Migration — audit event.** Validate audit event: its input, owner, output and failure boundary; record the revision and runtime environment, and preserve a reproducible result.
- **32 · Extension point — decision receipt.** Validate decision receipt: its input, owner, output and failure boundary; record the revision and runtime environment, and preserve a reproducible result.
- **33 · Cache validity — operator override.** Validate operator override: its input, owner, output and failure boundary; record the revision and runtime environment, and preserve a reproducible result.
- **34 · Concurrency — manual approval.** Validate manual approval: its input, owner, output and failure boundary; record the revision and runtime environment, and preserve a reproducible result.
- **35 · Shutdown — dry-run output.** Validate dry-run output: its input, owner, output and failure boundary; record the revision and runtime environment, and preserve a reproducible result.
- **36 · Data retention — queue cancellation.** Validate queue cancellation: its input, owner, output and failure boundary; record the revision and runtime environment, and preserve a reproducible result.
- **37 · Export safety — partial failure.** Validate partial failure: its input, owner, output and failure boundary; record the revision and runtime environment, and preserve a reproducible result.
- **38 · Artifact integrity — out-of-order event.** Validate out-of-order event: its input, owner, output and failure boundary; record the revision and runtime environment, and preserve a reproducible result.
- **39 · Documentation drift — webhook replay.** Validate webhook replay: its input, owner, output and failure boundary; record the revision and runtime environment, and preserve a reproducible result.
- **40 · Operator feedback — state drift.** Validate state drift: its input, owner, output and failure boundary; record the revision and runtime environment, and preserve a reproducible result.
- **41 · Recovery checkpoint — branch deletion.** Validate branch deletion: its input, owner, output and failure boundary; record the revision and runtime environment, and preserve a reproducible result.
- **42 · External adapter — release protection.** Validate release protection: its input, owner, output and failure boundary; record the revision and runtime environment, and preserve a reproducible result.
- **43 · Host assumptions — policy version.** Validate policy version: its input, owner, output and failure boundary; record the revision and runtime environment, and preserve a reproducible result.
- **44 · Security report — config validation.** Validate config validation: its input, owner, output and failure boundary; record the revision and runtime environment, and preserve a reproducible result.
- **45 · Regression evidence — test fixture.** Validate test fixture: its input, owner, output and failure boundary; record the revision and runtime environment, and preserve a reproducible result.
- **46 · Source provenance — integration test.** Validate integration test: its input, owner, output and failure boundary; record the revision and runtime environment, and preserve a reproducible result.
- **47 · Build reproducibility — remote contract.** Validate remote contract: its input, owner, output and failure boundary; record the revision and runtime environment, and preserve a reproducible result.
- **48 · Package layout — workflow status.** Validate workflow status: its input, owner, output and failure boundary; record the revision and runtime environment, and preserve a reproducible result.
- **49 · Install boundary — artifact retention.** Validate artifact retention: its input, owner, output and failure boundary; record the revision and runtime environment, and preserve a reproducible result.
- **50 · Upgrade path — incident review.** Validate incident review: its input, owner, output and failure boundary; record the revision and runtime environment, and preserve a reproducible result.

### Maintenance principle

Keep each boundary explicit: identify its owner, validate its input, define its output and preserve evidence before the next stage begins. A successful earlier stage is never proof that a later stage completed.

---

> “审证而后合，知变而后定。”
>
> Verify the evidence before merging; reconcile reality before declaring the result.
