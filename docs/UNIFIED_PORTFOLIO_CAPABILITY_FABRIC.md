# Unified Portfolio Capability Fabric v1

## One improvement, one contract, twelve product owners

The Portfolio Capability Fabric is the single cross-repository improvement programme for the current Ivan-VHS portfolio. It unifies discovery, ownership, integration declarations and delivery qualification. It does not merge twelve independent products into one source tree or pretend that a manifest makes an adapter operational.

SAM owns the portfolio graph and repository-delivery policy. Each repository remains the canonical owner of its source, native build, tests and product data. DAK owns the operating system and Mora application/session host; Reaper owns the language and compiler/runtime; Builder-UPT owns its own manifest-driven build planner and packager. These boundaries are enforced instead of copied across projects.

## Product families

| Family | Members | Unified outcome | Canonical owners |
|---|---|---|---|
| Hardware workbench | Pytyliki, OPlague | One operator workflow for processor evidence and device/driver evidence | Pytyliki: processor/benchmark; OPlague: device/driver |
| Creative media studio | DIND, Noi, VentuSample, Reaper | One production flow across projects/timeline, frame review, audio assets and automation | DIND: production state; Noi: review/look; VentuSample: all audio/DSP; Reaper: automation language |
| Engineering and delivery | Reaper, Builder-UPT, SAM, DAK | One lifecycle from source automation through reviewed build evidence and repository delivery to Mora-hosted apps | Reaper: language; Builder-UPT: local build plan/execution; SAM: PR policy; DAK: OS/application admission |
| Combat and instruction | Potreby, Kungen | Optional attributed technique references, without merging game and curriculum authority | Potreby: game mechanics; Kungen: authored curriculum and safety |
| Mathematical research | Kaskad | Independent research with reusable, pinned exact-computation evidence | Kaskad: definitions, proofs and research provenance |

## Non-negotiable invariants

- One canonical owner per capability; consumers use versioned contracts, pinned artifacts or explicit adapters.
- No private peer-source copying as an integration shortcut.
- VentuSample is the sole audio/DSP owner.
- Potreby retains exactly eight planned cells per fighter, each Hand, Foot or Guard, followed by deterministic procedural combat. Kungen remains the source of curriculum and safeguarding guidance.
- Kaskad definitions, conjectures, proofs and finite computational observations remain separate epistemic states.
- A planned or documented adapter is not a runtime connection. Runtime status changes only after producer/consumer conformance tests pass on exact pinned revisions.
- DAK's Mora shell is the app/session entry point; the DAK kernel does not absorb unrelated product source or host-only tools.
- SAM requests GitHub auto-merge only after fresh evidence and never bypasses branch protection, reviews or required checks.
- Build-Apt remains the expected shared build system, but it is not present in the connected repository inventory. Builder-UPT is separate and is not a substitute or alias.

## Delivery and qualification

1. Keep the portfolio map and SAM fleet registry in exact inventory agreement.
2. Publish or update the producer-owned contract and positive/negative/boundary fixtures.
3. Implement the producer export, then a consumer adapter on a separate branch.
4. Pin immutable producer commits/artifacts and test both sides against the same fixtures.
5. Mark an edge tested or integrated only when the matching evidence exists; keep unsupported edges explicitly disconnected.
6. Enable a repository for SAM's auto-merge request workflow only after its CI, required reviews and protection evidence are reviewed.
7. Promote user-facing or OS capabilities through canary, limited, broad and stable rollout with rollback evidence appropriate to the capability.

## Executable conformance gate

From the SAM repository root:

    python tools/portfolio_fabric.py
    python -m unittest discover -s tests -p 'test_portfolio_fabric.py' -v
    make test-portfolio-fabric

The validator checks repository identity and counts, family membership, integration endpoints, explicit runtime-connected flags, critical ownership rules, Build-Apt identity, and exact alignment between the portfolio map and the fleet registry. Unknown, stale, duplicate or missing entries fail closed.

Newly inventoried repositories are listed but remain disabled for auto-merge until their own checks and protections have been qualified. That is deliberate: portfolio visibility does not grant merge authority.

## Seven-app vertical slice under Engineering and Delivery

The seven-app suite is a coordinated application programme, not another portfolio consolidation family. Reaper publishes its versioned identity/ownership contract; DAK provides the Mora shell and native admission; VentuSample owns Cockos Project Desk and remains the only audio/DSP subsystem. Product implementation stays in each owner. The current changes are draft PRs and all integration edges remain disconnected until both sides pass conformance.
