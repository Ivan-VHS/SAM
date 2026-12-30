# SAM Neuro Integration v1

## Scope

SAM is the policy and orchestration control plane for the neural work already present across the Ivan-VHS repositories. It is not a claim that SAM contains a trained RVoid foundation model. The implementation separates provider routing, dense local inference, model contracts, cognitive evidence, memory, and domain-specific adapters.

## Adopted subsystems

| Source | Adopted capability | SAM surface | Maturity |
|---|---|---|---|
| Reaper / RVoid | Provider registry, local-first routing, request/response envelope, tool grants | `neuro/reaper/stdlib/rvoid_core.rpr`, Go and TypeScript routers | Contract + deterministic routers; Go execution runtime now covers text/code provider calls |
| Reaper / RVoid Transformer | Decoder-only Transformer descriptor: RMSNorm, RoPE, GQA, SwiGLU, parameter estimate, artifact identity | `neuro/reaper/stdlib/rvoid_model.rpr` | Contract only; no Transformer weights/runtime |
| Reaper Neural Systems | Bounded dense networks, validation, inference, SGD, training budget | Reaper fixtures and Pytyliki C11 core | Reference contract + native dense runtime |
| Pytyliki Neuro Suite | Sokk, Above AL, Jumpju, Diogo, Ghostery, SELITOL | `neuro/native/neuro_suite.c` | Executable C11 dense inference/training, batch, policy and metadata validation |
| Pytyliki Memory | Typed views, bounded arenas/pools, checkpoints and secure reset/free | `neuro/native/memory.c` | Executable C memory primitives |
| Pytyliki neural capacity evidence | Validate observed CPU/RAM/latency/steps against a caller-declared local budget | `neuro/reaper/examples/pytyliki_neural_metrics.rpr` | Reaper policy fixture; read-only evidence and recommendation only |
| Reaper / Kontexa | Structural Shield, semantic chunking, document context graph, glossary and numeric QA, motif timeline, rhythm heuristics, tension map, optional provider adapter | `neuro/kontexa/` | Executable document engine + deterministic cognition; provider is optional and not auto-invoked; editorial decisions remain approval-gated |
| Reaper / NeuroC | Read-only neurodata metadata, pseudonymous dataset/owner/consent/evidence references, inspect/plan/simulate only | `neuro/reaper/frameworks/banka/` | Reaper reference-runtime policy; neural writes, stimulation and host dispatch denied |
| Kaskad / Vyunenko cognitive functions | Recognition, normalization, feature extraction, compare, classify, compose, infer, predict, revise | `src/rust/cognitive.rs`, typed cognitive contract | Deterministic evidence ledger and operator primitives |
| Kaskad / AXIOM | Probability semantics, provenance, aleatory/epistemic uncertainty and non-invention of distributions | `neuro/docs/KASKAD_AXIOM_COMPUTATIONAL_REASONING_V1.md`, `neuro/docs/KASKAD_AXIOM_COMPUTATIONAL_RESEARCH_MODEL.md` | Research contract; application not implemented by the document |
| Kaskad / K3-ETM-25 | 25 formalizable research model candidates, schemas and reference vectors | `neuro/kaskad/` | Research registry only; all proof/implementation/review states remain explicitly pending |
| Kaskad / K3-ETM-114 | 114-stage plan × 25 models = 2,850 model-stage cells, per-model status snapshot and finite conformance corpus | `neuro/kaskad/K3_25_EXTENDED_MODELS_114_STAGE_*.json` | Plan/status snapshot only; 0 proven, 0 implemented, 0 independently reviewed |
| DAK | Canonical 20-profile neural catalogue and user-mode compute admission | `neuro/catalog`, `neuro/reaper/examples/dak_neural_service.rpr` | Synchronized contract + executable policy fixture |
| DAK / GUI neuro profile | Observe → measure → diagnose → propose → sandbox → validate → feature branch → human review | `neuro/contracts/dak-gui-neuro-profile.v1.json` | Supervised automation policy; does not invoke an LLM |
| VentuSample | Deterministic offline neural audio processing, worker-thread only, no audio callback or upload | `neuro/reaper/examples/ventusample_neural_audio.rpr` | Executable admission fixture |
| OPlague | Local device/driver evidence, unsigned/anomalous quarantine, human review; approved Windows lifecycle requests delegated to the OPlague operation boundary | `neuro/reaper/examples/oplague_neural_device.rpr` | Executable neural evidence/admission fixture; it does not execute host operations |
| MEMENTO | RIFT sticker/task/memo/alert contracts, lifecycle, explicit-time notification projection, workspace validation, restore guards and local-first memory lifecycle | `neuro/reaper/stdlib/memento_peer.rpr`, `memento_rift.rpr`, `memento_policy.rpr`, policy vectors, `cmd/mq-orchestrator/memory_ledger.go` | 86-entry Reaper peer catalog + RIFT/policy conformance and local metadata ledger; PWA shell and background delivery are not claimed |

| Ynifed | Decision records, YNI graph validation, bounded read-oriented NQL plans, typed YNQ records, proof admission and repository temporal-state contracts | `neuro/reaper/stdlib/ynifed_peer.rpr`, `ynifed_repository.rpr` | 86-entry Reaper peer catalog and repository contract checks; NQL execution and SQLite/filesystem/Git persistence adapters are not claimed |

## Runtime layers

1. **Admission:** validate schema, task, modalities, model lifecycle, provenance, consent, privacy mode, memory/compute budgets, deadline and effect list.
2. **Routing:** prefer local providers; remote providers are eligible only for explicit `remote_allowed` requests and verified remote trust. Lower numeric priority wins; equal priorities preserve registry order.
3. **Execution:** the C11 engine supports bounded dense feed-forward networks. Host adapters are required for actual model loading, tokenization, Transformer inference, accelerator execution and network transport.
4. **Response validation:** response identity and token budget must match the request and selected route. Citations remain references. Tool calls remain proposals and require request grants plus a separate host policy check.
5. **Cognition:** deterministic feature extraction and typed composition are executable. Inference requires evidence-backed premises and a versioned rule. Prediction remains a hypothesis with uncertainty. Revisions preserve counterexamples and prior claim history.
6. **Memory:** the ledger stores only opaque local payload references, content/source digests, a consent reference accepted only through a trusted local MemoryConsentVerifier, purpose and expiry metadata. Revocation creates a tombstone and deletion request; a trusted local storage adapter must confirm physical erasure.
7. **Specialist policies:** audio remains offline worker-only; device evidence remains local; approved host device changes are delegated through the managed executor; GUI auto-improvement remains supervised and feature-branch-only.

## Security invariants

- `local_only` is the default; no remote fallback is allowed for it.
- Unbound or merely validated providers cannot be called.
- Model descriptors do not prove that weights exist. The trusted loader must verify artifact digests and tensor inventories.
- Dense-network SGD is disabled unless its explicit training flag is enabled.
- Ghostery validates policy fields; it does not provide OS sandboxing or differential privacy.
- SELITOL validates peer metadata and quorum only; it does not transmit or aggregate model weights.
- DAK neural admission is user-mode CPU compute only, bounded to 16 MiB model memory, 512-wide vectors and 65,536 steps.
- VentuSample neural execution never runs in a real-time audio callback and never uploads audio.
- OPlague neural device policy never installs drivers or writes firmware.
- Memory payload bytes, secrets and personal content are not placed in SAM audit rows. Revocation is not represented as physical deletion until the storage adapter confirms it.
- Cognitive claims are computational records, not evidence of consciousness. A confidence score is not a formal proof.

## What SAM does not claim

No trained RVoid foundation-model weights, tokenizer, self-hosted decoder-only Transformer runtime, GPU backend, secure aggregation transport, semantic vector database, or production multimodal model is included by this integration. Runtime v1 can call configured third-party/local model servers, but it does not itself provide or train the underlying foundation model. The RVoid Transformer contract is preserved and testable; native Transformer inference remains a separate milestone.
