# MEMENTO × Ynifed bridge in SAM

**Version:** 1.0.0  
**Contract:** `sam.memento-ynifed-link.v1`  
**Operator surface:** `control-center/index.html#integrations`

## Purpose

SAM now has a unified integration surface for two complementary domains:

- **MEMENTO** owns local-first tasks, memos, alerts, typed RIFT records, Capsule snapshots, lifecycle, history and recovery.
- **Ynifed** owns engineering decision records, alternatives and revisions, YNI repository relationships, YNQ/NQL data/query contracts, evidence provenance and the bounded proof prototype.
- **SAM** owns the cross-system link contract, validation, operator-facing capability map and its own local metadata ledger. It does not replace either product's runtime.

The source projects remain independent owners. The bridge is a versioned interoperability contract, not an all-to-all synchronizer.

## Integrated data model

The Go package at `cmd/mq-orchestrator/internal/knowledgebridge` validates:

| Contract | Responsibility |
|---|---|
| `MementoRecord` | RIFT identity, kind, lifecycle, revision and source references |
| `DecisionRecord` | Ynifed decision identity, state, revision, alternatives and evidence references |
| `DecisionLink` | Links one RIFT record to one decision and requires shared evidence references |
| `RepositoryNode / RepositoryEdge` | Bounded YNI-style repository graph with known endpoints and approved relations |
| `YNQField` | Required-field and value-kind validation for text, number, boolean, list and map |
| `QueryPlan` | Bounded NQL read/explain/validate/plan operations |
| `ProofResult` | Three-valued PROVEN / REFUTED / UNKNOWN result with SHA-256 provenance and step budget |

The JSON Schema is `contracts/memento_ynifed_bridge.v1.json`.

## Shared workflow

1. Capture the current project context as a typed MEMENTO RIFT record or snapshot.
2. Create or select a Ynifed decision with alternatives, revision and evidence references.
3. Validate repository topology and typed query/data contracts before the bridge accepts the link.
4. Attach a proof result without collapsing its three-valued meaning. Only a valid PROVEN result satisfies the strict proof-admission helper.
5. Preserve the linked identifiers and shared evidence references in the owning persistence adapters; surface the capability and maturity map in the SAM Control Center.

The Go bridge is currently a pure validation layer. It does not yet persist MEMENTO records or Ynifed decisions, start SQLite stores in either product, execute a Z3 solver, perform remote peer transport or expose authenticated CRUD endpoints. The Control Center therefore distinguishes owner maturity from SAM integration maturity.

## Existing SAM memory adapter

SAM already contains a local-first metadata ledger and SQL schema. It stores opaque local payload handles, SHA-256 digests, source references, consent references, purpose, creation/expiry timestamps and tombstones. Storage requires a trusted local `MemoryConsentVerifier`. Revocation or expiry creates a deletion request; physical erasure is marked confirmed only after the trusted local storage adapter reports completion.

This metadata ledger is not the complete MEMENTO application and does not store note/task payload bytes.

## Front-end surface

The Control Center now includes:

- a MEMENTO capability panel and a Ynifed capability panel;
- separate maturity indicators for the owning project and the SAM bridge;
- direct links to the inspected RIFT, YNI and portfolio contracts;
- the shared capture → decision → validation → proof → preservation workflow;
- explicit non-goals and safety boundaries.

All displayed content is loaded from `control-center/integrations.json`. The browser validates its schema shape and restricts source links to reviewed SAM/Reaper GitHub repositories. `control-center/validate.py` applies the same source and status checks during local validation.

## Security and ownership invariants

- MEMENTO remains the authority for its task/memo/alert lifecycle and local payload persistence.
- Ynifed remains the authority for its decision archive, YNI/YNQ semantics and proof tooling.
- SAM links identifiers and evidence references; it does not copy private payloads into audit rows.
- Consent must be verified by a trusted local adapter. A client boolean is not proof of consent.
- Revocation is not represented as physical deletion until the storage owner confirms it.
- UNKNOWN and REFUTED proof outcomes are never accepted as PROVEN.
- NQL bridge plans are read-oriented and bounded; the bridge does not execute remote queries.
- No cloud synchronization, federation transport, service credentials, or automatic peer execution is introduced by this change.
