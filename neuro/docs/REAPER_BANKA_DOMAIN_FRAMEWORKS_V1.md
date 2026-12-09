# Banka domain frameworks v1

**Canonical language:** Reaper `.rpr`  
**Profiles:** 15  
**Maturity:** reference-runtime modules; separate parsers, native AOT and host dispatch are not claimed  
**Behavior:** inspect, validate and prepare review-only plans; no execution

## Domain map

| Profile | Architectural levels | Domain |
|---|---|---|
| Krios-ASM | Kora / Fundament / Systems-basement / Shipyard / Cradle tiers | Facility sensor and cryogenic-equipment evidence |
| Volt-C | Fundament / Servernaya / Buffet | Energy telemetry and offline load review |
| Structura | Kora / Fundament / Shipyard / Systems-basement | Structural observation and integrity evidence |
| FlowSync | Systems-basement / Shipyard / Cradle tiers | Facility flow telemetry and maintenance evidence |
| BioLog | Hypofis / Finishing / Research archive | Pseudonymous non-interventional biological research records |
| NutriScript | Buffet / Campus / Finishing | Meal-plan and allergen-review metadata |
| GenEdit | Finishing / Research archive / Hypofis | Genomic variant annotation and research provenance |
| MemLink | Archive / Hippocampus | Owner-controlled consent-based personal archive metadata |
| NeuroC | Hippocampus / Archive / Servernaya | Read-only neurodata dataset and consent metadata |
| ReWrite | Hippocampus / Campus / Broadway | User-authored profile versioning and provenance |
| Logistol | Dislocations / Shipyard / Broadway | Non-person equipment and asset routing plans |
| Taxon | Systematizator / Archive / Dislocations | Non-sensitive asset ontology and metadata classification |
| Reliant | Servernaya / Fundament / Broadway | Static review of declarative plans, effects and evidence |
| Polisy | Office / Hypofis / Broadway | Rights-preserving consent and governance policies |
| Lingua | Broadway / Campus | Accessible terminology mapping and transparent localization |

## Canonical language and contracts

The fifteen names are domain vocabulary profiles implemented as distinct Reaper-native modules. They do not claim fifteen separate lexers or parsers. Foreign dialects remain catalogued but not parsed until a separately versioned frontend, semantic bridge, source map, effect model, sandbox and conformance suite exist. This respects the VHS Language Fabric and the Reaper Semantic Core.

Every module exports `framework_manifest()`, `domain_contract()`, `operation_catalog()`, `capability_allowlist()`, `blocked_operations()`, `validate_request()`, `validate_record()`, `check_effect()` and `build_plan()`.

A request is `[request_id, pseudonymous_subject_or_asset_ref, purpose, authority_or_consent_ref, evidence_refs, mode]`. Only `inspect`, `plan` and `simulate` are accepted. There is no execute mode. Plans are marked `review-required`, `no-execution`, `no-host-dispatch` and `no-physical-side-effects`. Fixed positional record lists are used because the current grammar does not parse named record declarations.

## Fail-closed boundaries

The common helper denies physical device writes, fluid transfer, medical intervention/prescribing, biological administration, genome editing/synthesis, neural writes/stimulation, memory overwrite, identity mutation, movement of people, population assignment/ranking, coercion, military reassignment, sensitive classification, safety certification and remote control. Unknown effects are denied because each module has an explicit allowlist.

MemLink is archive metadata, not a memory-writing system. NeuroC is read-only dataset metadata, not a brain interface. ReWrite versions user-authored profiles, not identities. Logistol routes non-person assets, not people. Taxon handles non-sensitive assets or aggregates. Polisy validates consent, opt-out, non-coercion and anti-profiling invariants.

Existing `mora/archive_contracts.rpr` remains the pure archive validator. Existing `stdlib/neural_systems.rpr` remains the neural model contract. Banka adds no host privileges and does not connect to physical equipment.

## Verification

```sh
python -m reaper --check examples/banka_frameworks_smoke.rpr
python -m reaper examples/banka_frameworks_smoke.rpr
python -m unittest tests.test_banka_frameworks -v
python -m reaper --check examples/framework_registry.rpr
python -m reaper examples/framework_registry.rpr
```

Passing tests verifies only the declared reference-runtime behavior; it does not prove external DSL parsing, native AOT parity, hardware operation, clinical efficacy or reversible human cryopreservation.
