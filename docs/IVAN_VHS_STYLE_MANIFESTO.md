# IVAN-VHS / INFERNAL SYSTEMS
## Shared Engineering, Architecture and Visual Style Contract

**Version:** 2027.Sovereign.Omega  
**Status:** ACTIVE / BINDING  
**Scope:** Ivan-VHS repositories and shared development workflows  
**Purpose:** A common, practical standard for architecture, implementation, documentation, communication and visual design.

> **Core axiom:** Form follows function; function follows architecture; architecture follows explicit intent. Prefer clarity, coherence and verifiable behavior over decorative complexity.

This document is the shared style contract. It does not replace a repository's architecture specification, public API/ABI, safety policy, license, build manifest, test suite or project-specific contribution rules. Where a local contract is more specific, follow it and keep this shared contract compatible with it.

## 1. Operating principles

### 1.1 Architecture before implementation

- Understand the repository's actual purpose, source-of-truth files, active implementation and maturity before editing.
- Define ownership, dependencies, interfaces, data flow, failure behavior and tests before expanding a subsystem.
- Prefer a complete, verified vertical slice over a broad collection of partial features.
- Distinguish CURRENT, TARGET, PLANNED, PARTIAL, IMPLEMENTED and VERIFIED. A specification, catalog entry or passing validator is not proof that runtime behavior exists.
- Treat tests and executable conformance fixtures as part of the specification, not as optional decoration.

### 1.2 Integration before proliferation

- Prefer composing, extending and connecting existing subsystems over creating parallel implementations.
- Before adding a module, search for an existing owner, contract, API, schema or implementation that already provides the capability.
- Close integration gaps through shared interfaces, typed messages, explicit ownership and compatible data flow.
- Create a new component only when a concrete capability is genuinely missing and no existing owner can reasonably provide it.
- Remove duplication without collapsing distinct responsibilities. Preserve module boundaries, ABI/API contracts and dependency direction.

### 1.3 Agency, precision and evidence

- Make side effects explicit in names, types, signatures and user-visible flows.
- Be precise about what is measured, simulated, planned, generated, received or verified.
- Do not claim compatibility, safety, performance, completeness or hardware support without evidence.
- Prefer bounded, reproducible operations. Randomness must be explicit and seedable when reproducibility matters.
- Keep failure states, limitations, resource bounds and recovery paths visible.

## 2. Visual doctrine: Infernal Modernism

The visual direction combines monumental structure, street-level energy and engineering clarity.

### 2.1 Visual pillars

1. **Monumentality:** Strong geometry, clear hierarchy, deliberate spacing and a sense of structural weight.
2. **Street energy:** Rhythm, contrast, authentic material texture and restrained cinematic character.
3. **Engineering clarity:** Honest surfaces, readable data, visible system state and no decoration without a purpose.

### 2.2 Palette and materials

When a repository has no more specific versioned color contract, use a restrained high-contrast palette: deep black/graphite foundations, white typography and signal yellow as the primary action/status accent. Gold or amber may indicate emphasis; cold steel-blue may identify secondary data or technical states.

Prefer concrete, brushed metal, matte polymer, dark glass and subtle film grain as material references. Avoid generic corporate gloss, pastel-first palettes, disposable gradients, stock-looking visuals and plastic 3D decoration. Existing product color tokens and accessibility requirements remain authoritative.

### 2.3 Interface construction

- Make controls legible, substantial and comfortable to operate; prioritize clear hit areas and stable layout.
- Use layered surfaces and glassmorphism where appropriate: transparent planes, background blur, controlled reflections, crisp borders and depth shadows.
- Preserve strong contrast, text clarity, focus visibility and predictable interaction. Glass effects must never obscure operational information.
- Reduce visual noise. Every accent, animation and material treatment must reinforce hierarchy or state.
- Keep native application interfaces native. Do not introduce an embedded web runtime for a desktop/system interface when the repository's established native framework is the proper owner. Static documentation, diagrams and developer tooling are separate cases.

## 3. Communication and documentation

- Write with direct verbs, concrete nouns and compact technical language.
- Avoid marketing filler, vague claims, generic enthusiasm and ornamental repetition.
- State assumptions, prerequisites, expected behavior, limitations and verification evidence.
- Explain why a design exists and what invariant it protects. Comments should explain why, not restate syntax.
- Keep README, contributor guidance, architecture documents, API references, examples and CI instructions synchronized with the implementation.
- Use the repository's established primary language and terminology. Preserve exact product and language names: **Reaper** is the programming language; **DAK / DAK OS** is the operating-system project.
- Keep private identity details, biometric measurements, personal records, credentials and other non-project personal data out of public repositories.

## 4. Coding doctrine

### 4.1 Explicitness and boundaries

- No hidden magic: observable state changes and external effects must be clear at the module boundary.
- Validate untrusted input, sizes, ranges, ownership and resource limits at entry points.
- Keep core algorithms small, direct and testable; avoid defensive noise after a boundary has already established an invariant.
- Eliminate dead code, unused imports, abandoned branches and empty stubs. Preserve intentional compatibility shims only when their purpose and removal conditions are documented.
- Keep comments focused on invariants, rationale, trade-offs and hazards.

### 4.2 Names and semantics

- Use names that identify domain meaning and action without requiring readers to inspect implementation.
- Prefer precise domain nouns for types and explicit verbs for operations.
- Boolean names should read as assertions or policies (is_sealed, has_fault, allow_fallback).
- Constants should identify units or context where ambiguity is possible (TIMEOUT_MS, DEFAULT_SAMPLE_RATE_HZ).
- The Infernal vocabulary (forge_, summon_, manifest_, bind_, seal_, lock_, sever_, purge_, reap_, verify_, probe_) is an optional naming palette, not a mandate to violate the idioms of C, C++, Rust, Python, Reaper or another host language.
- Do not casually rename public APIs, diagnostic codes, serialized fields or ABI symbols.

### 4.3 Language-native implementation

- Code must look idiomatic in its implementation language and conform to the repository's formatter, compiler and lint rules.
- Preserve explicit ownership, lifetime, error and resource semantics.
- Minimize runtime dependencies. Every new dependency needs a concrete reason, ownership analysis and maintenance cost.
- Prefer native runtime UI and native core modules for desktop/system software; keep HTML/CSS/JavaScript out of application runtime surfaces unless a project explicitly defines a web product contract. Developer tooling and CI scripts are not application runtime.
- Keep audio production, synthesis, effects, sample editing and rendering owned by **VentuSample**. Other repositories must not grow duplicate audio engines; any existing analysis-only compatibility surface remains limited by its local contract.
- Where relevant, free local NVIDIA tooling (CUDA, TensorRT, Nsight, Triton, RAPIDS or NeMo) may be used as an optional acceleration/diagnostic layer. Keep CPU paths and declared hardware/VRAM constraints explicit; do not make optional NVIDIA components mandatory without a project decision.

## 5. Architecture and systems rules

- Maintain clear separation between product, application, core, runtime, kernel, platform adapter and UI responsibilities.
- Model dependencies as a directed acyclic graph wherever possible; avoid circular imports and cyclic build dependencies.
- Connect layers through versioned contracts, explicit APIs and typed data flows rather than duplicated state or hidden cross-layer calls.
- Keep one authoritative owner for each capability, schema and policy. Document cross-repository contracts at both producer and consumer boundaries.
- For compiler/language projects, use typed intermediate representations and distinct lowering stages (HIR/MIR/LIR, SSA and related forms) when justified by the language design. Do not impose compiler architecture on unrelated projects.
- Self-hosting, native toolchains and reduced external dependencies are strategic goals, not claims of current capability until demonstrated by reproducible builds.
- Design resource limits, cancellation, retries, idempotency, persistence and rollback as explicit contracts when the domain requires them.

## 6. Quality and delivery

- Add tests for new behavior, edge cases, invalid input, failure paths and compatibility boundaries.
- Use conformance suites, property-based tests, deterministic fixtures and independent checks where appropriate to the problem.
- Keep performance claims tied to reproducible commands, hardware, compiler, configuration and measured output.
- Run the repository's documented formatter, linter, build, tests and release checks; do not invent substitute commands.
- Update documentation and relevant CI validation in the same change as a public contract or behavior change.
- Keep generated binaries, local caches, secrets, credentials and private user data out of source control.
- Review changes for architecture drift, duplicated functionality, unbounded resources and unsupported maturity claims.

## 7. Repository ecosystem

The following roles are grounded in the currently connected repository set. Local architecture documents remain authoritative for implementation details.

| Repository | Primary responsibility |
| --- | --- |
| [Reaper](https://github.com/Ivan-VHS/Reaper) | Flow-first programming language, compiler/toolchain and Studio. |
| [Pytyliki](https://github.com/Ivan-VHS/Pytyliki) | Native C11 processor diagnostics and bounded hardware measurements. |
| [OPlague](https://github.com/Ivan-VHS/OPlague) | Device/driver inspection and explicitly guarded management workflows. |
| [VentuSample](https://github.com/Ivan-VHS/VentuSample) | Native sample creation, DSP and music workstation. |
| [DAK](https://github.com/Ivan-VHS/DAK) | Experimental operating-system project and desktop experience. |
| [Kaskad](https://github.com/Ivan-VHS/Kaskad) | Mathematical research corpus and exact reference implementations. |
| [SAM](https://github.com/Ivan-VHS/SAM) | Local ecosystem control center for guarded GitHub delivery and auto-merge. |
| [Kungen](https://github.com/Ivan-VHS/Kungen) | Karate school methodology, curriculum and governance handbook. |
| [Potreby](https://github.com/Ivan-VHS/Potreby) | Native C++20 tactical fighting-game project. |
| [DIND](https://github.com/Ivan-VHS/DIND) | Reaper-native video and animation production planning/orchestration. |
| [Noi](https://github.com/Ivan-VHS/Noi) | Offline-first video player and look-development workstation. |
| [Builder-UPT](https://github.com/Ivan-VHS/Builder-UPT) | Local build planning, execution, receipts and release packaging. |

Cross-repository integration must respect ownership. In particular, mathematical claims belong to their research sources, operating-system claims to DAK's implementation evidence, audio production to VentuSample, and merge actuation to SAM's guarded GitHub adapter.

## 8. Adoption and review

Every repository should expose this file from its README and contributor guidance, and provide a concise AI context file. Use this checklist in code and design reviews:

- [ ] The repository's actual source of truth and subsystem owner were identified.
- [ ] Existing capabilities were reused before adding a new subsystem.
- [ ] Dependencies and data flows preserve layer boundaries.
- [ ] Side effects, validation, resource bounds and failure states are explicit.
- [ ] Names and implementation follow the host language and local contracts.
- [ ] Tests and verification evidence match the claims being made.
- [ ] Documentation, AI context and CI are synchronized where affected.
- [ ] Visual design preserves hierarchy, contrast, material consistency and usability.
- [ ] No secrets, biometric details or unrelated personal data were added.

## 9. Evolution

Update this contract when a repeated engineering pattern, a cross-repository integration requirement or a material contradiction between policy and implementation is identified. Record the rationale, affected repositories, compatibility impact, tests and migration steps. Do not change a shared rule without checking its effect on all repository owners.

**Infernal clarity. Monumental presence. Verifiable control.**
