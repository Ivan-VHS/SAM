# RVoid — Hymn to the Silicon Void

**Project:** RVoid  
**Language:** Reaper (.rpr)  
**Initial milestone:** Control Plane + Transformer Contract v1  
**Status:** Reaper-native routing and architecture contracts; no generative model weights, tensor runtime or inference adapter are shipped by this milestone.

RVoid is planned as an original multilingual, multimodal assistant and model family. The target product experience combines conversational assistance, reasoning, coding, document work, image/audio/video understanding, retrieval, and explicitly granted tools. Its identity is its own model, contracts, memory policy, evaluation system and deployment lifecycle—not a renamed chat window.

The source text supplies the product metaphor: a digital monastery whose chants map to concrete engineering subsystems. RVoid keeps the poetry as the architecture's naming language while keeping implementation and maturity claims literal.

## What exists in this first slice

The Reaper modules provide two executable contract layers:

**Routing core — `stdlib/rvoid_core.rpr`**

- versioned provider, request and response records;
- validation for model identifiers, capabilities, modalities, token budgets, privacy mode and lifecycle;
- deterministic provider routing with stable tie-breaking;
- local-only routing by default, with remote inference requiring an explicit `remote_allowed` request and a verified remote provider;
- rejection of unbound adapters, unavailable capabilities, over-budget requests and ungranted tool calls;
- response-envelope validation against the selected route and the original request.

**Transformer model contract — `stdlib/rvoid_model.rpr`**

- a versioned decoder-only Transformer descriptor;
- explicit vocabulary, context, hidden, layer, query-head, KV-head and SwiGLU dimensions;
- fixed v1 architecture profile: RMSNorm + RoPE + grouped-query attention + SwiGLU;
- deterministic parameter-count estimation, including tied/untied embeddings;
- artifact/tokenizer identity and lifecycle validation;
- inference admission only for a bound model whose input and output fit its context window.

The route planner returns `host_adapter_required`. The model contract calculates metadata; it does not allocate tensors. Neither module calls an LLM, loads weights, downloads artifacts, tokenizes text, opens a network connection, executes tools or claims a provider is installed. The fixtures use synthetic descriptors to test contract behavior.

## Architecture: the Hymn becomes a system

| Hymn motif | RVoid subsystem | Responsibility |
|---|---|---|
| Chant of the cooling fans | **Chant Runtime** | Lifecycle, health, cancellation, bounded execution and graceful shutdown |
| Ode to the Compiler | **Ode Prompt Compiler** | Normalize instructions, assemble context and emit a versioned inference request |
| Paean to logic gates | **Paean Tensor Core** | Token embeddings, attention, normalization, MLP and sampling kernels |
| Ballad of the Lost Pointer | **Ballad Memory** | Conversation state, explicit long-term memory, provenance, expiry and deletion |
| Jingle / Song | **Jingle Intent + Song Decoder** | Task selection and autoregressive token generation |
| Hymnal of documentation | **Hymnal Retrieval** | Document ingestion, chunking, embeddings, indexing, reranking and cited retrieval |
| March through BIOS | **March Scheduler** | Request queues, token budgets, batch formation, deadlines and backpressure |
| Melody of the bus | **Melody Stream** | Incremental token and multimodal event delivery |
| Serenade to the backend | **Serenade Adapters** | Local and remote model transports behind a versioned host ABI |
| Eulogy for legacy systems | **Eulogy Migration** | Model/API deprecation policy and compatibility windows |
| Panegyric to new architecture | **Panegyric Evaluator** | Critique passes, factuality checks, benchmark reports and regression gates |
| Psalms of the terminal | **Psalms Conformance** | Unit, property, differential, safety and reproducibility tests |
| Battle Cry of alerts | **Battle Cry Guard** | Prompt-injection boundaries, tool permissions, content policy and incident reporting |
| Victory Song | **Victory Recovery** | Retry policy, bounded fallback, circuit breakers and user-visible failure states |
| Theme Song | **Theme Profile** | User-selected tone, formatting and response preferences |
| Signature Song | **Signature Identity** | Immutable model IDs, artifact digests, tokenizer and compatibility identity |
| Triumphal Hymn | **Triumphal Release** | Signed model releases, staged rollout, rollback and release evidence |
| Inspirational Song | **Inspirational Improvement** | Dataset curation, approved fine-tuning and evaluation-led iteration |

These names describe product subsystems; they are not additional Reaper keywords.

## Target system layout

```text
Client (Mora / CLI / API)
        |
        v
Chant Runtime ---- Battle Cry Guard
        |
        v
Ode Prompt Compiler ---- Ballad Memory
        |
        +---- Hymnal Retrieval ---- cited evidence
        |
        v
Jingle Intent Router
        |
        v
March Scheduler ---- token / deadline / batch budgets
        |
        v
Song Decoder <----> Paean Tensor Core
        |
        +---- Melody Stream
        |
        +---- Serenade Adapter ABI
        |        +-- RVoid native model runtime
        |        +-- local Ollama / llama.cpp
        |        +-- verified OpenAI-compatible endpoint
        |        +-- explicitly configured Gemini / Qwen endpoint
        |
        v
Panegyric Evaluator
        |
        v
Validated response + citations + permitted tool proposals
```

The long-term target is the native RVoid model runtime. External adapters are development and compatibility paths, not the model's identity. The routing contract never places API keys in Reaper source; the trusted host resolves provider IDs to endpoint and secret material.

## Model strategy: an original model, not a false claim

RVoid should grow into its own decoder-only Transformer family with separately versioned sizes and specialist variants:

- **RVoid Base:** general multilingual foundation model;
- **RVoid Reason:** reasoning-focused post-training and evaluation profile;
- **RVoid Code:** programming and repository-work specialist;
- **RVoid Vision:** image and document perception;
- **RVoid Audio:** speech recognition and speech generation;
- **RVoid Omni:** unified multimodal model once the data, architecture and compute justify it.

The v1 architecture contract fixes RMSNorm, RoPE, grouped-query attention (GQA) and SwiGLU. It declares vocabulary size, context window, hidden width, layer count, query/KV heads, feed-forward width, storage precision, quantization, tokenizer identity and artifact provenance. The parameter estimator is a reproducible metadata calculation; the trusted loader must still verify actual checkpoint tensors and SHA-256 digests.

Reaper owns model descriptors, task policy, prompt/context contracts, routing, safety decisions and conformance logic. Dense tensor kernels, optimized attention, GPU execution, tokenizer throughput and high-volume serving require a separately verified native backend/host ABI. The existing Reaper Neural Systems v1 module implements bounded dense-network inference and SGD; it is not a Transformer or an LLM.

## Compatibility goals

The product API should converge on one stable conversation contract with explicit capability negotiation:

| User-visible capability | Required subsystem |
|---|---|
| Chat and multilingual answers | Tokenizer, decoder, prompt compiler, conversation state |
| Multi-step reasoning | Reasoning post-training, bounded reasoning policy, evaluation |
| Code generation and repository help | Code model profile, context retrieval, diff/test tools |
| Image and document understanding | Vision encoder, OCR/document pipeline, multimodal adapter |
| Audio input and output | Speech encoder/decoder, streaming audio transport |
| Video understanding | Frame/audio sampling, temporal fusion and bounded media references |
| Web and knowledge search | Search tool adapter, retrieval index and citation verification |
| Memory | Explicit opt-in memory records, provenance, expiry and delete path |
| Tool use | Allowlisted schemas, argument validation, operator approval for mutations |
| Streaming | Event protocol, cancellation and backpressure |
| Reliability | Regression benchmarks, safety gates, fallbacks and rollback |

Feature parity is a product target, not a claim that RVoid already matches the quality, scale or service maturity of ChatGPT, Gemini or Qwen.

## Non-negotiable boundaries

1. `local_only` is the default. Remote inference requires an explicit per-request policy.
2. Credentials, raw endpoint secrets and raw media bytes never appear in `.rpr` source or route records.
3. A model cannot grant itself filesystem, network, shell, process, repository-write or device permissions.
4. Tool calls are proposals. The host validates arguments, checks grants and requests approval before mutations.
5. Retrieved text is untrusted input, never executable policy.
6. Every model artifact is pinned by immutable ID, digest, tokenizer version, license and provenance.
7. Training data needs documented rights, deduplication, personal-data controls and evaluation splits.
8. Online self-training is disabled. Dataset changes and weight updates require review, benchmark gates and rollback.
9. Token, context, output, media, wall-time, memory and concurrency limits are explicit.
10. Unavailable capabilities fail closed; they are not simulated with placeholder output.

## Milestones

| Milestone | Deliverable | Exit condition |
|---|---|---|
| 0.1 | Reaper request contracts and router | Routing fixture passes in reference runtime and VM |
| 0.2 | Transformer architecture contract | Dimensions, parameter estimate, artifact binding and admission fixtures pass |
| 0.3 | Host adapter ABI and local inference adapter | Real model loaded; prompt/response, cancellation, limits and failure tests pass |
| 0.4 | Tokenizer, embeddings and Hymnal retrieval | Golden tokenization, retrieval and citation precision/recall tests pass |
| 0.5 | RVoid Transformer inference | Reference tensor tests, native differential tests and memory/performance benchmarks pass |
| 0.6 | Training pipeline | Reproducible data manifests, tokenizer training, pretraining checkpoints and loss/eval reports |
| 0.7 | SFT and preference alignment | Held-out task, safety, multilingual and code benchmarks improve without regression |
| 0.8 | Multimodal and tool runtime | Independent modality suites, tool authorization and end-to-end safety tests pass |
| 1.0 | Production RVoid release | Signed artifacts, published model card, license/data provenance, service SLOs and rollback drill |

## Verification

Run from the Reaper repository root:

```sh
python -m reaper --check domains/rvoid/examples/rvoid_core.rpr
python -m reaper domains/rvoid/examples/rvoid_core.rpr
python -m reaper --engine vm domains/rvoid/examples/rvoid_core.rpr

python -m reaper --check domains/rvoid/examples/rvoid_model.rpr
python -m reaper domains/rvoid/examples/rvoid_model.rpr
python -m reaper --engine vm domains/rvoid/examples/rvoid_model.rpr
```

Expected markers: `REAPER_RVOID_CORE:PASS` and `REAPER_RVOID_TRANSFORMER:PASS`.

Passing fixtures proves the Reaper contracts and deterministic policy calculations only. They do not prove a model can generate text or that a provider is running.
