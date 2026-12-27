# SAM Ecosystem Portfolio v2

## Authority

This registry is SAM's canonical, machine-readable view of the configured portfolio and its declared contract topology. Reaper remains the source-language and shared contract-policy authority. The existing rollout declaration file remains the source of producer/consumer declarations; this file adds identity, observed repository accessibility, lifecycle evidence and a normalized graph.

## Repository reconciliation — 2026-12-25

Eight of the ten registered repositories were readable through the connected GitHub integration during this pass. Requests for Ynifed and MEMENTO returned HTTP 404. A 404 does not distinguish a deleted repository from a private, renamed or otherwise inaccessible repository. Both references remain in the portfolio, but fleet automation is disabled until access can be re-established.

Potreby is intentionally not added: it is accessible but is not part of the existing SAM/Reaper portfolio allow-list.

## Integration lifecycle

- `DECLARED`: a source contract lists the relationship. No implementation claim.
- `IMPLEMENTED`: an adapter path and immutable Git blob SHA are recorded.
- `TESTED`: a named integration test passed for an exact commit SHA.
- `VERIFIED`: the same commit passed CI and produced a traceable artifact with SHA-256.

The initial graph is deliberately `DECLARED`. No adapter or integration is promoted based only on a manifest, README, or repository presence.

## Version policy

Component releases use SemVer 2.0.0. Consumers pin the exact contract identifier, including major/minor suffix. The validator and JSON Schema reject wildcards and non-major/minor identifiers. Floating contract versions are forbidden. Breaking changes require a new major contract and an evidence-backed migration; compatible additive changes increment minor; patches cannot change the contract.

## CI

`tools/validate_ecosystem_portfolio.py` checks the declaration source, unique component identities, contract endpoint sets, complete producer/consumer edges, evidence requirements and the fleet automation allow-list. The accompanying unittest suite covers negative cases. The existing portfolio-spine workflow retains its shared DAK architecture gate.

## Boundaries

The registry does not merge repositories, transfer domain ownership, create runtime dependencies, or imply that a source declaration is an installed adapter. Existing language, ABI, safety, runtime and product boundaries remain authoritative in each repository.
