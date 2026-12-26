# SAM AI Runtime Execution v2

**Status:** executable foundation and host contracts. This document distinguishes verified code from hardware/provider integrations that still require a host adapter or licensed model artifact.

## Implemented in this branch

### Verified local model registry
\`cmd/mq-orchestrator/local_model_runtime.go\` provides:

- a versioned \`sam.local-model.v1\` manifest and bounded \`sam.dense.f64.v1\` binary format;
- an out-of-band trusted SHA-256 pin for the complete manifest;
- an independent SHA-256 check for the weights;
- immutable \`model_id@version\` registration (a version cannot be republished with a different artifact digest);
- strict JSON decoding, no unknown fields, bounded dimensions/parameters/memory, finite weights/biases, symlink-free relative paths, mandatory license, dataset provenance and rights reference;
- local CPU inference with linear, ReLU, tanh and sigmoid layers, finite-value checks and context cancellation.

The dense artifact stores row-major float64 weights and then float64 biases for each layer, in manifest order. The expected manifest digest must be provisioned by a trusted installer or host policy; it must not be copied from the same untrusted model download.

### CPU/GPU execution boundary
\`LocalInferenceRuntime\` selects a verified GPU adapter when a host provides one. GPU output is independently checked for the expected shape and finite values. CPU fallback is explicit, never implicit when a configured GPU backend fails.

The \`GPUInferenceBackend\` interface is a device adapter contract, not a claim that a DX12/Vulkan/CUDA backend or signed driver is bundled in this branch. Existing \`NeuroRuntime\` local-provider adapters may also route text inference to a locally installed Ollama/llama.cpp-compatible service. A local endpoint is not equivalent to an in-process GPU driver.

### Governed memory and hybrid retrieval
- \`EncryptedMemoryStore\` uses AES-256-GCM, a host-supplied 32-byte secret, atomic file publication, restricted permissions, symlink rejection and authenticated payload digests.
- \`MemoryLedger\` is synchronized and records consent, scope, purpose, expiry and deletion tombstones. Snapshots are sorted and must be restored through a trusted consent verifier.
- \`HybridRAG\` uses a verified local embedding model plus lexical unigram/bigram feature hashing, BM25 and cosine similarity. It returns source refs, source digest and content digest.
- RAG documents require consent receipt, purpose, license, rights reference and an expiry no longer than one year. Search never returns a citation without a source identity.

The feature hashing stage is a deterministic input encoding; it is not a pretrained tokenizer and is not itself a semantic embedding model. Semantic retrieval quality requires a real, licensed embedding artifact registered with an out-of-band manifest pin.

### Agent tool planner/executor boundary
\`AgentToolScheduler\` accepts only a host-registered tool name, exact capability, strict object schema, bounded arguments, idempotency key, optional human approval and resource budget. It sends the proposal to \`AgentToolSandbox\`; it does not run shell commands or invoke arbitrary executables. Tool output is explicitly untrusted and must be validated before it is fed back into a model.

A host must implement actual operating-system isolation (for example a restricted process/container, filesystem namespace, no-new-privileges, syscall policy and network namespace). Passing memory/output budgets into an interface does not enforce them by itself.

### Cross-project task handoff
\`ProjectTaskRouter\` routes only registered source/target/capability/task/modality combinations. Payloads remain opaque \`local://\` references; the host verifies bytes against SHA-256 and rights metadata. Private/restricted transfers require an approval verifier. Target results must echo the input digest and carry their own local output ref, SHA-256 and evidence refs. Replays with a changed envelope are denied.

\`DefaultEcosystemHandoffPolicies()\` catalogs routes to DAK, Reaper, Pytyliki, VentuSample, DIND, OPlague, Kaskad, Kungen and Potreby. This is a route catalogue; the host must still register each target adapter before that route can execute.

### Evaluation and recovery
\`EvaluateLocalModel\` requires a non-empty golden set, checks tolerance, finite outputs, latency and repeatability. \`RecoveringInferenceBackend\` bounds retries, validates backend outputs, opens a circuit after a configured failure threshold and routes to an explicit fallback backend.

The evaluator does not replace domain metrics. Image identity, audio fidelity, video temporal consistency, mathematical proof validity and device compatibility each require their own labelled corpus and independent validation gates.

## Modality ownership and current maturity

| Task | Owning project | Current executable foundation | Remaining production gate |
|---|---|---|---|
| Text / code reasoning | Reaper + SAM | Existing provider-neutral text completion runtime; local endpoint adapters; SAM dense CPU primitives | Select and pin a licensed LLM artifact or verified local provider; quality corpus; actual host deployment |
| Embeddings / retrieval | SAM + Kungen | Dense model adapter, encrypted memory and lexical+vector RAG | Licensed embedding model weights, relevance corpus, Kungen source-ingestion adapter |
| Numeric validation | Pytyliki + SAM | C11 inference primitives and native numeric conformance | Tensor-format adapters, quantization/calibration corpus, measured SIMD/GPU implementations |
| Device risk | OPlague + DAK | Read-only inventory/evidence and deterministic policy gates | Signed local classifier artifact and labelled driver/device corpus; human approval remains mandatory |
| Music / audio | VentuSample | ONNX manifest validation and offline neural backend interface | Real ONNX Runtime worker, signed/licensed music weights, audio golden sets and target hardware |
| Image / vision | DAK/Kavun + DIND | GPU resource runtime and vision-search planning contracts | Reference-conditioned model adapter, artifact resolver, licensed vision weights and image QA corpus |
| Video | DIND | Story/shot plans, model descriptors and quality/continuity contracts | Actual provider/renderer/encoder adapter, real video weights/provider, temporal QC and a master artifact |
| Research / mathematics | Kaskad | Formal claim/proof/evidence separation | Retrieval/proposal adapters; AI suggestions must never be promoted to proofs automatically |
| Game opponent | Potreby | Match-local adaptive tactical policy with deterministic fallback | Replay corpus, fairness/calibration metrics; learned policies stay optional |

## Not claimed by this branch

- No pretrained LLM, diffusion, image, audio or video weights are bundled.
- The dense model format is not GGUF, ONNX or a general Transformer implementation.
- No native GPU driver/compute kernel backend is bundled by \`GPUInferenceBackend\`.
- No OS sandbox implementation is bundled by \`AgentToolSandbox\`.
- Project handoff adapters are host-registered; the catalogue does not create remote services by itself.
- Removing an encrypted file is not proof of physical erasure from SSD wear-leveling, backups or filesystem journals.

## Acceptance gates

1. Run \`go test -race -count=1 ./...\` in \`cmd/mq-orchestrator\`.
2. Run the existing native C11 neural and secure-memory suites.
3. Add a signed or installer-pinned manifest trust root and artifact provenance receipt for every production model.
4. Add a real sandbox-host integration test (denied filesystem escape, denied network by default, bounded memory/output, kill on deadline).
5. Add provider/backend conformance tests and a measured CPU-vs-GPU parity report.
6. Add licensed domain golden sets and adversarial cases for each modality.
7. Register project adapters one by one and test the handoff route, approval, digest and rollback behavior.
8. Only mark a modality \`production\` after real model/runtime/hardware/provider evidence, privacy review, rollback and operator ownership are present.
