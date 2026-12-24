# MEMENTO + Ynifed adoption in SAM

**Status:** Reaper contract adapters and conformance tests adopted in SAM.  
**Target:** `Ivan-VHS/SAM`  
**Source snapshot:** `Ivan-VHS/Reaper@1e39880d97eefcb239cc1b9b585470e68a5d2a12`  
**Migration record:** `.migration/memento-ynifed-adoption.v1.json`

## What moved

### MEMENTO

SAM now carries the MEMENTO peer contract, the RIFT record/workspace contract, the deterministic attention policy and its canonical JSON policy vectors:

- `neuro/reaper/stdlib/memento_peer.rpr`
- `neuro/reaper/stdlib/memento_rift.rpr`
- `neuro/reaper/stdlib/memento_policy.rpr`
- `neuro/contracts/memento-policy-vectors.v1.json`

This adds the sticker/task/memo/alert validation surface, lifecycle rules, explicit-time notification projection, workspace checks and stale-safe restore guard. The existing SAM `MemoryLedger` remains the local metadata/consent/retention boundary. Payload bytes stay behind opaque local handles.

### Ynifed

SAM now carries the Ynifed peer and repository contracts:

- `neuro/reaper/stdlib/ynifed_peer.rpr`
- `neuro/reaper/stdlib/ynifed_repository.rpr`

The adopted surface includes decision records, YNI graph validation, bounded read-oriented NQL plans, typed YNQ record checks, strict proof admission, repository nodes/edges and decision revisions. The full 86-entry peer system catalog is retained.

## Boundaries preserved

- MEMENTO time is supplied by the caller. These modules do not read a wall clock, schedule work, send notifications or create network effects.
- The RIFT/Ynifed adapters validate contracts and policy. They do not silently become new merge authorities; SAM's existing GitHub adapter remains the only provider-side write boundary.
- A local outbox is not proof of delivery. A deletion tombstone is not proof of physical erasure.
- Ynifed query plans are validated as read-oriented plans; no NQL query engine or SQLite/filesystem/Git persistence adapter is claimed by this adoption.
- The separate MEMENTO browser PWA presentation/storage shell is not copied into the SAM control plane. SAM adopts the domain contracts and reuses its existing local-first metadata ledger rather than shipping a second application shell.

## Verification

The conformance file `neuro/reaper/tests/memento_ynifed_integration.rpr` exercises both 86-entry catalogs, valid and malformed records, lifecycle transitions, explicit-time projections, stale restore rejection, graph constraints, read-only query operations, typed records and proof admission.

The Reaper adoption workflow is extended to run these checks against the exact pinned Reaper source revision recorded above. The contract suite is considered verified only when that workflow passes on the migration pull request.
