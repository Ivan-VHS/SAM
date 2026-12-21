# Unified Neuro Runtime v1

## Purpose

This is the first executable provider layer for the SAM Neuro subsystem. It turns the existing route planner into a bounded text/code inference path while keeping SAM's merge-queue control plane separate.

The runtime is an adapter host, not a trained foundation model. It does not ship model weights, a tokenizer, a native Transformer, a GPU backend, a vector database or a training corpus.

## Request path

1. The host assembles a typed request, conversation history, model capability requirements and explicit tool grants.
2. NeuroRouteRequest selects one bound provider according to task, modality, privacy, trust and token budgets.
3. NeuroRuntime.Complete resolves the provider endpoint and a host-owned credential reference, then sends one bounded HTTP request.
4. The provider-specific response is normalized into NeuroCompletionResult.
5. The runtime validates response identity, output token budget and each function-call proposal against the exact granted tool list.
6. The caller persists conversation state and decides whether a proposed tool call is safe and authorized. The runtime never executes tools.

## Provider adapters

| Adapter | Wire protocol | Typical provider | Endpoint configuration |
|---|---|---|---|
| openai_responses | OpenAI Responses API | OpenAI models | Defaults to https://api.openai.com/v1/responses; set OPENAI_API_KEY through the host secret resolver |
| anthropic_api | Anthropic Messages API | Claude | Defaults to https://api.anthropic.com/v1/messages; set ANTHROPIC_API_KEY; API version defaults to 2026-10-21 |
| gemini_api | Gemini Interactions API | Gemini | Defaults to https://generativelanguage.googleapis.com/v1beta/interactions; set GEMINI_API_KEY |
| qwen_api | OpenAI-compatible Responses API | Qwen / DashScope | Configure the regional DashScope .../compatible-mode/v1 base URL; set DASHSCOPE_API_KEY |
| openai_compatible | Chat Completions API | Compatible hosted endpoints | Configure the vendor's /v1 base URL; remote credentials resolve from OPENAI_API_KEY unless overridden |
| ollama | Local OpenAI-compatible Chat Completions | Ollama | Defaults to http://127.0.0.1:11434/v1/chat/completions |
| llama_cpp | Local OpenAI-compatible Chat Completions | llama.cpp server | Configure its loopback /v1 endpoint |

For a Google Vertex AI Interactions endpoint, configure the complete project/location URL ending in /interactions, set AuthHeader to Authorization, AuthScheme to Bearer and point CredentialEnv at the host's short-lived access-token reference. Remote custom endpoints such as DashScope regions and generic OpenAI-compatible servers must also provide AllowedHosts with the exact trusted hostname. The standard OpenAI, Anthropic and Google API hosts have built-in defaults. API keys and access tokens must never be committed to the provider registry.

## Host integration

The Go package is currently part of cmd/mq-orchestrator and exposes these host-facing types:

- NeuroRuntime: provider registry, endpoint map, HTTP client, credential resolver and response byte ceiling.
- NeuroEndpointConfig: endpoint URL, credential environment reference and API-specific headers/version.
- NeuroCompletionRequest: route request, system instruction, conversation messages and tool schemas.
- NeuroCompletionResult: normalized text, model/provider identity, usage, finish reason and tool proposals.

The host should construct NeuroRuntime from trusted configuration. CredentialEnv is a name/reference, not a key. The default resolver reads the named environment variable; production hosts should supply a secret-store-backed SecretResolver.

Example configuration shape (model IDs, credentials and model capabilities are deployment-specific):

~~~go
runtime := &NeuroRuntime{
    Providers: []NeuroProvider{configuredProvider},
    Endpoints: map[string]NeuroEndpointConfig{
        configuredProvider.ID: {
            BaseURL:        "https://api.openai.com/v1/responses",
            CredentialEnv: "OPENAI_API_KEY",
        },
    },
}
result, err := runtime.Complete(ctx, NeuroCompletionRequest{
    Route:             request,
    SystemInstruction: "Follow the application policy.",
    Messages: []NeuroChatMessage{
        {Role: "user", Content: "Review this change."},
    },
})
~~~

## Safety and privacy guarantees

- local_only still cannot select a remote provider.
- Remote providers require HTTPS and an exact host allowlist. Local providers may use HTTP only on loopback addresses.
- URL user-info, query strings and fragments are rejected; HTTP redirects are not followed.
- Credentials are resolved by the trusted host and are never included in request records or logs.
- Calls are bounded by the request deadline and an 8 MiB response limit.
- Provider-side conversation persistence is disabled for OpenAI Responses and Gemini Interactions requests (store: false).
- Anthropic requests use the current API version header and omit sampling fields that are not accepted by the current version.
- Tool calls are parsed as proposals, checked against the exact granted tool names and required to contain JSON-object arguments. They are never run by the runtime.
- No automatic retry occurs; this avoids accidental duplicate inference and duplicate provider charges.
- Only text and code input is executable in v1. Streaming, images, audio, video, embeddings, reranking and model training are rejected until their own data contracts and tests are implemented.

## Validation

Run the existing Go and TypeScript test commands from the repository root:

~~~sh
cd cmd/mq-orchestrator && go test ./...
cd ../../src/ts && npm test
~~~

The Go tests exercise protocol payloads/parsers with local HTTP test servers; they do not call commercial providers or require API keys.
