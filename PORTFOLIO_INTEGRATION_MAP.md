# Portfolio integration map

**Owner:** SAM  
**Inventory snapshot:** 30 December 2026  
**Scope:** the 12 repositories visible in the connected `Ivan-VHS` GitHub account.

This is the portfolio-level source of truth for deciding what should be consolidated, what should exchange contracts, and what must remain an independent product. It complements (and does not replace) product-specific architecture and adapter manifests.

## Consolidate into coherent workbenches

### Hardware & Device Workbench — Pytyliki + OPlague

Bring processor discovery, bounded benchmarks, device inventory and driver-package inspection into one operator-facing workbench with two modules:

- **Processor / Performance:** owned by Pytyliki.
- **Devices / Drivers:** owned by OPlague.

OPlague already documents an optional native metric cross-check through the Pytyliki ABI. Keep hardware probing and driver evidence in their respective owners; read-only inspection must not become an implicit host mutation.

### Creative Media Studio — DIND + Noi + VentuSample + Reaper

Use DIND as the production/project and timeline owner, Noi as the playback/frame-review/look-development workspace, and VentuSample as the sole audio production and DSP engine. Reaper remains the one canonical automation language.

A real bridge already exists on the Noi side: `Noi/reaper/noi_dind_bridge.rpr`. It plans optional scale/VFX work and declares temporal-quality checks, but it does not execute AI inference or render media. DIND's integration registry and machine-readable peer map are being updated to register this existing bridge. Runtime connection remains unverified.

Audio stays in VentuSample. DIND consumes rendered WAV stems and provenance; it must not grow a parallel sampler, DSP collection or audio engine.

### Engineering & Delivery — Reaper + Builder-UPT + SAM + DAK

Connect, but do not collapse, the responsibilities:

- **Reaper:** source language, compiler, runtime and Reaper-authored automation.
- **Builder-UPT:** project manifests, deterministic build plans, explicitly confirmed local execution and packaging.
- **SAM:** CI/PR eligibility, queue policy, auto-merge requests and reconciliation.
- **DAK:** OS, native ABI, services, Mora session and application admission.

Builder-UPT can eventually publish build-plan and packaging receipts for SAM to consume as evidence. SAM must not become a build executor, and Builder-UPT must not become a merge-policy engine.

**Build-Apt is not present in the connected repository inventory.** Builder-UPT is a separate product and is not being renamed or treated as Build-Apt. The shared Build-Apt integration remains unresolved until its actual repository is accessible.

## Connect without merging product identity

### Potreby + Kungen — Combat and Instruction

Share only stable, source-attributed technique references or optional training metadata. Keep the products separate:

- Potreby owns its game, fighter data and deterministic round engine. Its canonical planning loop remains exactly eight slots per fighter, each selecting Hand, Foot or Guard.
- Kungen owns its authored school curriculum, technique explanations, progression, safety notes and handbook.

A game move is not automatically an authoritative curriculum statement, and curriculum text must not silently change game balance or combat mechanics.

### Kaskad — Independent mathematical research

Keep Kaskad independent. Reaper, DIND or other consumers may use narrowly scoped exact-computation fixtures and reproducible evidence, but definitions, conjectures, proofs and finite computational observations must remain distinct.

## Cross-cutting integration rules

1. DAK is the OS/application host, not a place to merge every product's private source into the kernel.
2. SAM is the repository delivery control plane, not a replacement for each repository's build or test process.
3. Every peer exchange has an explicit owner, version, compatibility rule and failure behavior.
4. A source snapshot, manifest, example script or generated plan is not proof of runtime integration.
5. No driver operation, provider job, build execution or merge is inferred from the presence of a contract.
6. Keep integration maturity explicit: specified → implemented → tested → integrated → release-verified.

## Existing DAK source portfolio

DAK currently materializes pinned source snapshots of Pytyliki, Reaper, OPlague, VentuSample, Kaskad, SAM, Potreby and DIND under `source-portfolio/`. These are ordinary tracked files with provenance and integrity checks, not kernel dependencies; synchronization does not imply automatic build or execution.

## Executable conformance

The single cross-repository improvement is implemented as the SAM Portfolio Capability Fabric. Its ownership boundaries and rollout sequence are documented in [Unified Portfolio Capability Fabric v1](docs/UNIFIED_PORTFOLIO_CAPABILITY_FABRIC.md). Run python tools/portfolio_fabric.py or make test-portfolio-fabric to verify that this map and the fleet allow-list describe the same twelve repositories, preserve the five consolidation families, and do not overstate runtime-connected integrations.

## Machine-readable record

See [`portfolio-integration-map.v1.json`](portfolio-integration-map.v1.json) for repository ownership, family membership, integration edges, maturity and portfolio invariants.
## Ivan-VHS seven-app suite — product ownership, not a new consolidation family

The seven product surfaces are coordinated through one versioned Reaper contract. They are not a sixth consolidation family and do not alter the twelve-repository inventory:

| App | Canonical owner | Current vertical slice |
|---|---|---|
| Cockos | VentuSample | Read-only RPP Session Inspector inside the existing Workstation |
| Kavun | DAK | Local photo library; provider-backed visual search is still separate |
| Ka-bon | DAK | Integer-minor-unit local ledger using the existing approval money ABI |
| Gloverty | DAK | Allowlisted rule editor and dry-run; no scheduler or executor |
| Po | DAK | Allowlisted app command index and explicit external URL permissions |
| Illidia | DAK | Existing native game catalogue with search; launch stays disabled until package admission is verified |
| Unify | DAK | Manual, bounded JSON transfer; no device pairing or background sync |

Reaper owns the app identity, owner, maturity and host-admission contract at Reaper/.architecture/application-suite.v1.json. DAK owns Mora discovery and launch admission. Cockos remains a VentuSample Workstation module and is not currently a DAK launch target. VentuSample remains the sole audio/DSP owner.

Implementation is tracked in [DAK PR #1240](https://github.com/Ivan-VHS/DAK/pull/1240), [VentuSample PR #737](https://github.com/Ivan-VHS/VentuSample/pull/737), and [Reaper PR #1439](https://github.com/Ivan-VHS/Reaper/pull/1439). All are draft; build and CI qualification is pending. Their presence does not imply a runtime-connected cross-repository edge.
