# SAM Unified Product Mesh

SAM, Ynifed and MEMENTO form one product system with non-overlapping authority. This contract is the integration boundary; it is not a claim that every adapter is already connected to a production runtime.

## Responsibility split

- **SAM / Gatehouse** is the only control plane for repository policy, PR eligibility, queue planning and GitHub auto-merge requests. GitHub remains the final merge authority.
- **Ynifed** supplies decision records, alternatives, provenance, read-only repository relationships and local proof-validation results. It cannot approve or merge a PR.
- **MEMENTO** supplies local-first context, append-only lifecycle events, bounded history, snapshots and restore previews. Its payloads remain local by default.

## Canonical flow

`Observe → Decision Evidence → Local Context Event → Gatehouse Evaluation → GitHub Auto-Merge Request → Host Reconciliation`

The front-end hub lives at `control-center/integrations/`. It is a discovery and runbook surface; desktop applications remain native/local processes and are not represented as browser-hosted apps.

## Safety and data boundaries

SAM receives typed references, digests and trust scopes, not copies of private decision or memory payloads. Neither decision evidence nor memory history can substitute for required checks, current-head human approval, resolved review threads or repository rules. Missing or stale evidence fails closed. MEMENTO restore remains an explicit operation in the MEMENTO surface and is never triggered by SAM.

## Verify

Run `python integrations/mesh/meshctl.py validate --root .` from the SAM checkout. The validator checks the contract, frontend catalogue and (when present) every file recorded in the upstream SHA-256 manifest.
