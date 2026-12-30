# SAM Unified Neuro Runtime v1 — strict offline profile

## Purpose

This runtime is a local inference boundary for SAM Neuro. It does not ship foundation-model weights, tokenizers, a vector database, a corpus or device drivers. The DAK Offline AI host is the shared text-model endpoint. SAM's Go runtime also contains a small local dense-model registry and CPU/GPU adapter contract for bounded numerical tasks.

## Offline request path

1. The host assembles a typed request and explicit tool grants.
2. Routing admits only a locally registered model and the local_only privacy mode.
3. The local model endpoint must be numeric loopback HTTP (127.0.0.1 or ::1); DNS names are rejected.
4. The runtime sends one bounded request with no credentials, no proxy and no redirect following.
5. Responses are normalized and checked against the request/token/tool contract.
6. Tool calls remain proposals. Application code must independently validate and approve every side effect.

## Supported local text adapters

| Adapter | Endpoint | Use |
|---|---|---|
| llama_cpp | http://127.0.0.1:8765/v1/chat/completions | DAK Offline AI / llama.cpp Chat Completions |
| ollama | Explicit numeric loopback Chat Completions endpoint | Existing local Ollama-compatible host, when installed |

Hosted OpenAI, Anthropic, Gemini, Qwen, Vertex AI and arbitrary OpenAI-compatible providers are disabled by the strict offline route policy. The runtime no longer reads provider API-key environment variables or calls a SecretResolver.

## Local model registry

The Go model registry loads bounded local dense-model artifacts only after manifest pinning, SHA-256 verification, path/symlink checks, architecture validation and provenance/licence review. The built-in CPU backend is the reference implementation; a GPU adapter is selected only after its local readiness check succeeds. Model support is currently dense inference, embedding, reranking and classification within the native contract limits. This is not a general Transformer/LLM replacement and does not bundle trained model weights.

## Explicit non-goals in v1

Image, audio, video, OCR, streaming, hosted search and automatic model training are not silently routed through a text-only backend. They require their own local model formats, manifests, resource budgets, execution providers and conformance suites. A missing model produces an unavailable result, not a cloud fallback.

## Validation

~~~sh
PYTHONPATH=neuro python -m unittest discover -s neuro/tests -p 'test_kontexa*.py' -v
cd cmd/mq-orchestrator && go test ./...
~~~

These suites use local test servers and deterministic fixtures; they do not contact commercial providers.
