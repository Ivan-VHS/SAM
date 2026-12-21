# Continuity Doctrine v1
## An original setting translated into mandatory repository law

**Status:** normative cross-repository engineering doctrine  
**Applies to:** every source file, document, dataset, automation, interface, test, build, release and public claim in this repository  
**Relationship:** additive to the repository's existing constitution, architecture, security policy, ownership map and domain-specific engineering standards. Narrower safety and ownership rules remain authoritative.

## 1. Foundational chronicle

Human civilization is scattered across an immense field of inhabited systems. Distance delays command. Supply routes break. Messages can arrive damaged, falsified or too late. Ancient instruments remain in service long after their makers are gone. Every settlement must therefore be capable of defending its own integrity while remaining interoperable with the wider network.

No central authority can rescue every outpost in time. Survival depends on local competence, verified procedures, bounded resources, independent reserves and trustworthy evidence. A system that cannot explain its state cannot be trusted. A system that cannot recover from failure is not complete. A promise without a test is only a rumor.

Every repository is treated as a self-governing stronghold:
- public APIs are controlled gates;
- modules are bounded districts with explicit responsibilities;
- dependency and delivery paths are supply routes;
- CI and tests are watch stations and field exercises;
- signed or hashed artifacts are sealed cargo;
- logs, traces and audit records are the historical archive;
- rollback and restore procedures are evacuation routes;
- security controls are the perimeter;
- documentation is the map that allows the next crew to survive.

This is an original engineering setting. Do not copy names, characters, factions, places, slogans, symbols, distinctive iconography, text or visual trade dress from another fictional universe. Use neutral, repository-owned terminology.

## 2. The ten immutable laws

1. **Continuity before spectacle.** Reliability, correctness, recovery and maintainability outrank decorative complexity and feature count.
2. **Every stronghold must stand alone.** A failure in one module, process, device, service, dependency or remote peer must not silently collapse unrelated capabilities.
3. **Every gate has an owner.** Public interfaces, privileged actions, data mutations and release decisions require explicit contracts, authority and auditability.
4. **Unknown is not success.** Missing evidence, unavailable checks, ambiguous telemetry and unverified behavior must remain visibly unknown or blocked.
5. **No mutation without a proof path.** Validate preconditions, execute within bounds, verify postconditions, then commit. Failed verification must not publish partial state.
6. **Resources are finite.** CPU, memory, storage, queues, recursion, retries, time and external calls require explicit limits.
7. **Trust is earned at every boundary.** Treat files, archives, devices, network messages, plugins, models, generated output and user input as untrusted until validated.
8. **Preserve the old truth while changing the system.** Version contracts, maintain compatibility where promised, migrate transactionally and retain rollback evidence.
9. **Readiness is demonstrated, never declared.** A roadmap, manifest, mock, catalog entry, passing metadata check or generated document is not proof of implementation.
10. **The archive must outlive the incident.** Decisions, provenance, test commands, failures, recovery steps and release evidence must be reproducible and reviewable.

## 3. Mandatory 100-control engineering array

All 100 controls are mandatory in every repository. Each control must be realized as an executable tool, validator, test, CI gate, runtime guard, structured audit or equivalent verifiable mechanism in the repository's supported stack. A heading, promise, placeholder, stub, mock-only check or manual assertion without evidence does not satisfy a control.

When a product surface does not exist, implement a guard that verifies its absence and prevents accidental introduction. This is still a required control; no control may be waived, left blank or marked inapplicable. Prefer native, stack-compatible implementations and reuse existing infrastructure rather than adding duplicate frameworks.

### A. Architecture and boundaries — C001–C010
- **C001** Maintain a current architecture map showing runtime surfaces, entry points and deployment boundaries.
- **C002** Maintain a module and subsystem inventory with an accountable owner for each item.
- **C003** Generate or validate a dependency graph; detect cycles and undeclared dependencies.
- **C004** Enforce one clear composition root for each independently launched application or service.
- **C005** Detect duplicate entry points, shadow implementations and conflicting sources of truth.
- **C006** Validate module ownership and forbid cross-domain writes that bypass declared interfaces.
- **C007** Record consequential architecture decisions with context, alternatives and migration consequences.
- **C008** Map trust boundaries and privileged boundaries between processes, modules, devices and external systems.
- **C009** Validate configuration against a versioned schema and reject unknown or unsafe values.
- **C010** Detect drift between declared architecture, build graph, manifests and actual repository layout.

### B. Contracts and state transitions — C011–C020
- **C011** Keep machine-readable contracts for every public API, file format, protocol and external integration.
- **C012** Validate all external input before domain logic or resource allocation.
- **C013** Use stable, typed error categories; never turn an unknown or failed result into success.
- **C014** Specify ownership, lifecycle, mutation and cleanup semantics for every resource-bearing type.
- **C015** Make multi-step state changes transactional or explicitly document and test partial-progress semantics.
- **C016** Enforce idempotency for retryable operations and duplicate event delivery.
- **C017** Give long-running operations explicit deadlines, cancellation and bounded progress reporting.
- **C018** Run compatibility checks for promised API, ABI, schema and artifact-format versions.
- **C019** Version serialized data and reject malformed, unsupported or truncated records safely.
- **C020** Keep generated interfaces and reference documentation synchronized with canonical contracts.

### C. Correctness and verification — C021–C030
- **C021** Maintain unit tests for critical domain rules and invariants.
- **C022** Maintain integration tests across real module and process boundaries.
- **C023** Test every claimed native, hardware, runtime or deployment target on that target or label the boundary unverified.
- **C024** Cover empty, minimum, maximum, malformed, overflow and adversarial boundary cases.
- **C025** Fuzz parsers, decoders, serializers and other hostile-input surfaces with bounded resource budgets.
- **C026** Use property-based, differential or independent-oracle checks for critical algorithms where possible.
- **C027** Verify deterministic replay for operations that claim reproducibility.
- **C028** Preserve golden fixtures and regression cases for previously discovered failures.
- **C029** Exercise failure injection for storage, I/O, dependency, concurrency and external-service boundaries.
- **C030** Publish test results with exact commands, target, toolchain, revision and explicit skipped/unverified checks.

### D. Security and trust — C031–C040
- **C031** Scan commits and build outputs for leaked credentials, tokens, private keys and accidental secrets.
- **C032** Run stack-appropriate static analysis and compiler diagnostics as required quality gates.
- **C033** Scan dependencies and packages for known vulnerabilities and record the disposition of findings.
- **C034** Generate a machine-readable software bill of materials for every distributable software artifact.
- **C035** Validate dependency licenses, notices, source attribution and redistribution obligations.
- **C036** Verify artifact provenance and integrity; distinguish a digest from a trusted signature or attestation.
- **C037** Audit least privilege for processes, tokens, files, devices, services and automation identities.
- **C038** Test sandbox and isolation boundaries for plugins, scripts, extensions and untrusted execution.
- **C039** Run hostile-input security cases against parsers, archives, path handling and protocol boundaries.
- **C040** Record security-relevant actions in a tamper-evident or access-controlled audit trail.

### E. Resource and performance discipline — C041–C050
- **C041** Define memory ceilings and test allocation failure, leaks and ownership cleanup.
- **C042** Define CPU and latency budgets for critical paths and enforce regressions in CI where measurable.
- **C043** Bound disk usage, file sizes, cache growth, temporary files and persistent queues.
- **C044** Bound every queue and apply backpressure or an explicit overflow policy.
- **C045** Bound recursion, graph depth, parser nesting and traversal work.
- **C046** Check integer overflow, alignment, offsets, lengths and size calculations before allocation or access.
- **C047** Bound timeouts, retries, concurrency and external calls with a finite operation budget.
- **C048** Detect data races, deadlocks, handle leaks and resource-lifecycle violations using suitable analyzers or tests.
- **C049** Keep repeatable benchmarks for critical operations and track meaningful performance regressions.
- **C050** Provide safe dry-run or read-only behavior before destructive, privileged or irreversible operations.

### F. Data integrity and determinism — C051–C060
- **C051** Validate persistent records and imported datasets against explicit schemas and invariants.
- **C052** Version migrations and test upgrade, downgrade or forward-recovery behavior as promised.
- **C053** Use atomic replacement for files and manifests; never expose partially written final artifacts.
- **C054** Test transaction boundaries and durability separately from in-memory success.
- **C055** Test crash consistency and restart recovery at state-changing boundaries.
- **C056** Provide backup and restore procedures and verify restored state, not merely backup creation.
- **C057** Hash canonical inputs and outputs when integrity or reproducibility is claimed.
- **C058** Inject clocks and time sources; test ordering, expiry, time zones and clock discontinuities.
- **C059** Preserve source, version, author or generator, license and transformation provenance for imported content.
- **C060** Define retention, deletion, export and privacy behavior for stored user or project data.

### G. Resilience and recovery — C061–C070
- **C061** Isolate independent failure domains with process, module, resource or permission boundaries.
- **C062** Use circuit breakers or equivalent suppression for repeatedly failing remote or unstable dependencies.
- **C063** Define graceful degradation and an explicit list of capabilities that remain available during failure.
- **C064** Use bounded retries with backoff and jitter where retry is safe; never retry non-idempotent work blindly.
- **C065** Provide a verified fallback or alternate path for critical dependencies where the domain requires one.
- **C066** Detect single points of failure in critical execution, storage, identity and delivery paths.
- **C067** Define rollback or compensation for every state-changing release and migration.
- **C068** Exercise startup recovery, interrupted-operation recovery and corrupted-state handling.
- **C069** Separate liveness, readiness and dependency health; a process existing is not proof of service health.
- **C070** Rehearse disaster recovery and record recovery time, recovery point and unresolved limitations.

### H. Observability and operational evidence — C071–C080
- **C071** Emit structured logs with stable event names and useful context.
- **C072** Expose metrics for resource use, errors, throughput and latency at critical boundaries.
- **C073** Propagate trace context across distributed or asynchronous boundaries where such boundaries exist.
- **C074** Attach stable correlation IDs to operations, jobs, tests and audit records where useful.
- **C075** Redact secrets and sensitive payloads before logs, traces, crash reports or support bundles are persisted.
- **C076** Make health states truthful and machine-readable; missing instrumentation must not display green.
- **C077** Use stable diagnostic codes and actionable remediation text for user-facing failures.
- **C078** Preserve audit records for privileged changes, releases, policy decisions and data mutations.
- **C079** Provide a bounded support bundle that captures relevant state without leaking secrets.
- **C080** Maintain incident runbooks, alert thresholds and clear ownership for critical failures.

### I. Build, dependencies and delivery — C081–C090
- **C081** Pin and report the supported compiler, runtime, SDK and build-tool versions.
- **C082** Maintain reproducible dependency locks and detect undeclared or drifting dependencies.
- **C083** Verify reproducible builds for every target where reproducibility is claimed.
- **C084** Isolate builds from undeclared host state, network drift and ambient credentials.
- **C085** Hash release artifacts and compare them with the tested build outputs.
- **C086** Sign releases or provide a documented integrity-verification mechanism appropriate to the distribution model.
- **C087** Preserve build provenance: source revision, dependencies, toolchain, configuration and target.
- **C088** Test the supported platform and architecture matrix; unsupported targets must fail clearly.
- **C089** Enforce artifact size, startup, memory and performance budgets where they are part of the product contract.
- **C090** Test release rollback, package replacement and upgrade recovery before declaring delivery readiness.

### J. Governance, usability and truthful claims — C091–C100
- **C091** Keep contributor instructions, local setup and a verified first-success path current.
- **C092** Define code ownership, required review and separation of duties for sensitive changes.
- **C093** Keep generated documentation, API references and examples synchronized with the implementation.
- **C094** Record user-visible changes, compatibility impact, migrations and known limitations in release notes.
- **C095** Test accessibility, keyboard operation, scaling and localization for interactive surfaces; use an absence guard for headless products.
- **C096** Make safe defaults standard; provide confirmation, undo or explicit irreversibility boundaries for destructive actions.
- **C097** Minimize personal data, secrets and retained telemetry; make collection and deletion behavior explicit.
- **C098** Validate external links, examples, images, media licenses and source attributions in published material.
- **C099** Gate every public capability claim against source, test and target evidence; distinguish planned, partial, experimental and verified.
- **C100** Produce a periodic repository health report covering all controls, owners, evidence, regressions and unresolved risks.

## 4. The operating doctrine for every change

A change follows this sequence:

1. **Reconnaissance:** read the repository's architecture, product contract, ownership map, security rules and relevant tests before editing.
2. **Containment:** identify affected modules, trust boundaries, resource budgets, public contracts and rollback path.
3. **Construction:** use the repository's native stack and existing build system. Do not add a second framework or duplicate subsystem without a documented need.
4. **Verification:** run focused tests first, then the relevant integration, security, performance and release checks. Test both normal and failure paths.
5. **Sealing:** publish only after postconditions pass. Keep the previous stable state recoverable.
6. **Evidence:** report exact changed paths, commands, outcomes, commits, target limitations and remaining risks.

A failed gate blocks the claim it protects. It must not be bypassed by weakening a test, deleting evidence, changing a threshold without rationale or relabelling a failure.

## 5. Production resilience profile

Every production-bound subsystem must use the following controls where relevant to its execution boundary: bulkheads, finite resource budgets, deadlines, bounded retries, circuit breaking, panic/exception containment, health/readiness separation, transactional state changes, durable audit evidence, backup/restore and tested rollback.

Interactive products must preserve accessibility, focus, keyboard use, safe defaults, clear destructive-action boundaries and complete undo where reversibility is promised. Headless products must maintain an automated guard against accidental introduction of an unsupported interactive surface.

## 6. Repository-specific commandment

Use only the profile matching the current repository. These profiles refine the universal controls and do not transfer ownership across repositories.

### Pytyliki
Keep processor discovery safe and read-only by default. Separate ISA support from OS-enabled execution state; never execute unsupported instructions during discovery. Every public native ABI must specify widths, alignment, ownership, capacities, errors and versioning. Keep arithmetic, benchmark and target evidence reproducible.

### Reaper
Preserve the exact language name Reaper and the canonical semantic contract. Treat parser, type system, IR, compiler passes, object writer, ABI, runtime and diagnostics as separately verifiable boundaries. Every transformation requires preconditions, invariant preservation and a real post-verifier. Never describe a host/reference path as native target execution without target evidence.

### OPlague
Keep device and driver-package inspection read-only. Treat package files, archives, paths, metadata and binary structures as hostile. Bound entry count, decompression, recursion, offsets, sizes and arithmetic. Preserve provenance; a candidate match is not a compatibility certification.

### VentuSample
Keep audio generation deterministic and offline unless a separate real-time architecture is designed and verified. Preserve the C11/C++20 implementation boundary; do not add Python implementation or Python helper tooling. Validate PCM dimensions, sample counts, channel counts, sample rates, buffer bounds and DSP graph limits before allocation or rendering. Audio modules belong here, not in unrelated repositories.

### Duck operating-system repository
Keep kernel, boot chain, host tools, user-space services and desktop surfaces separate. Gate privileged operations through explicit capabilities. Define lifecycle and checked arithmetic for memory, IPC, storage, packages and drivers. Host simulations and browser surfaces are not evidence of kernel or hardware execution. Qualify every boot claim by exact image, firmware, architecture and tested path.

### Kaskad
Keep definitions, axioms, conjectures, proofs, counterexamples and computational observations distinct. Use exact arithmetic for exact claims. Record assumptions, precision, rounding and error bounds for approximations. Every experiment must preserve algorithm version, seed, source revision and input checksum. Computation alone cannot promote a conjecture to a theorem.

### Ynifed
Preserve the ownership boundaries between decision records, federation manifests, data-language prototypes, proof artifacts and application orchestration. Validate graph, temporal and storage invariants transactionally. Do not claim durable database guarantees, distributed consistency or proof completion without the corresponding implementation and recovery evidence.

### MEMENTO
Preserve local-first behavior, explicit time inputs, typed state transitions, privacy minimization and deterministic projections. Persistence, undo and recovery must restore complete state and relationships, not merely the visible presentation. Do not claim peer discovery, synchronization or mesh transport unless the transport exists and is tested.

### SAM
Treat merge eligibility as a policy decision based on the current pull-request head, required reviews, branch protection and completed checks. Unknown, stale or missing evidence blocks eligibility. Never bypass protection, force a merge or equate a request for auto-merge with proof that a merge is safe. Preserve a full audit trail for policy decisions.

### Kungen
Prioritize safe learning, clear technique descriptions, source provenance and licensed media. Distinguish verified reference material, personal notes, hypotheses and material requiring an instructor. Explain which practices require a supervised training space. Do not claim official lineage, certification authority, medical effect or universal suitability without reliable evidence.

## 7. Evidence ledger

For every control C001–C100, maintain a repository-side record of:
- implementation path and accountable owner;
- executable command, test or CI gate;
- evidence location and last verified revision;
- current status: implemented, partial, planned or blocked;
- concrete remaining work and acceptance criteria.

All 100 entries must exist. Empty evidence is not a pass. A policy file does not prove its own implementation. A control remains partial until its executable mechanism and test evidence pass. Review the ledger after architectural changes and before every release.

## 8. Final rule

The repository is not strengthened by louder claims, larger catalogs or more layers of ceremony. It is strengthened when every boundary is understood, every resource is bounded, every mutation is verified, every failure has a recovery path and every claim can be reproduced by another engineer.
