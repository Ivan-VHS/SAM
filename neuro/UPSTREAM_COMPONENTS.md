# Neuro subsystem provenance and license notices

This directory integrates first-party components and versioned contracts from the Ivan-VHS repository portfolio at the explicit repository owner's request. Each component keeps its source identity and maturity boundary.

## Imported executable source

| SAM path | Source repository/path | Source blob SHA | License |
|---|---|---|---|
| `neuro/native/neuro_suite.h` | `Ivan-VHS/Pytyliki/src/neuro_suite.h` | `927b329eaf71e4010869f7116674cff892be23c8` | MIT |
| `neuro/native/neuro_suite.c` | `Ivan-VHS/Pytyliki/src/neuro_suite.c` | `8481646cbe23f889ceff55fccf1e4964cd233daa` | MIT |
| `neuro/tests/test_neuro_suite.c` | `Ivan-VHS/Pytyliki/tests/test_neuro_suite.c` | `6c37b7f9f7239422e3d90546937fff9a1068158a` | MIT |
| `neuro/native/include/pytyliki/memory.h` | `Ivan-VHS/Pytyliki/modules/memory/include/pytyliki/memory.h` | `a18e588bc73fbde61c82b36c511c032f8a91d3b8` | MIT |
| `neuro/native/memory.c` | `Ivan-VHS/Pytyliki/modules/memory/src/memory.c` | `bb61becaefa81da8d12c173b627a519f043964ff` | MIT |
| `neuro/tests/test_memory.c` | `Ivan-VHS/Pytyliki/tests/test_memory.c` | `70378e77ccd866a251a6607e9b48563cefa507c6` | MIT |

The MIT notice is preserved in [PYTYLIKI-MIT.txt](licenses/PYTYLIKI-MIT.txt).

## Reaper language contracts and fixtures

The following sources were copied from `Ivan-VHS/Reaper`: RVoid routing and Transformer contracts, the general neural contract and dense neural systems, examples/conformance fixtures, and the KONTEXA cognitive-layer specification. The source repository is Apache-2.0; its license is preserved in [REAPER-APACHE-2.0.txt](licenses/REAPER-APACHE-2.0.txt).

The SAM paths are under `neuro/reaper/`, `neuro/schemas/`, `neuro/contracts/` and `neuro/docs/`. The source digest for every imported item is pinned in [UPSTREAM_MANIFEST.json](UPSTREAM_MANIFEST.json). The original source repository remains authoritative for future changes.

## Kaskad research registry

Kaskad's K3-ETM-25 research catalogue, its schema, K3 reference vectors, conformance fixtures, facility availability example and AXIOM computational research model are preserved under `neuro/kaskad/` and `neuro/docs/`. Kaskad's Apache-2.0 license is preserved in [KASKAD-APACHE-2.0.txt](licenses/KASKAD-APACHE-2.0.txt). The catalogue explicitly describes itself as a research-model catalogue, not a theorem registry; all 25 imported entries remain unproved, unimplemented and unreviewed.

## Read-only NeuroC domain contract

Reaper's Banka common safety contract and `banka.neuroc.v1` profile are preserved under `neuro/reaper/frameworks/banka/`. NeuroC accepts pseudonymous neurodata dataset/owner/consent/channel/evidence metadata and permits only inspect/plan/simulate. Neural writes, stimulation, synaptic injection and motor-pattern writes are denied; the shared contract provides no execute mode, host dispatch or physical side effects. The standalone SAM fixture exercises these prohibitions.

## First-party policy and research specifications

The DAK neural catalogue, neural-system contract, GUI neuro profile and neural-service admission fixture were copied from `Ivan-VHS/DAK`. DAK's current `LICENSE` explicitly states that no general reuse license has been granted for original repository content. Their inclusion here is an owner-directed internal portfolio integration, not a claim that these files are permissively licensed or may be redistributed independently. Obtain separate written permission before external redistribution.

The following policy/reference documents and fixtures were also integrated from first-party portfolio repositories:
- Pytyliki's Neuro Suite, memory arena notes, neuro-suite schema, capacity-evidence contract and read-only resource-budget Reaper fixture.
- VentuSample's offline neural-audio worker policy.
- OPlague's local read-only neural-device evidence policy.
- Kaskad's cognitive-functions, AXIOM computational-reasoning and K3-ETM-25 research specifications (Apache-2.0).
- MEMENTO's local-first persistence and recovery engineering notes.

These documents are retained as source references. Their presence does not transfer ownership or alter the source repositories' licensing terms.

## Update policy

When updating imported content:
1. Record the exact source repository, path, commit/blob SHA and license.
2. Preserve the relevant upstream copyright and license notices.
3. Keep source maturity claims intact; do not upgrade a contract-only specification into a runtime claim.
4. Do not overwrite local SAM changes without a three-way review.
5. Keep SAM's new adapters and tests separately attributable from copied upstream code.
