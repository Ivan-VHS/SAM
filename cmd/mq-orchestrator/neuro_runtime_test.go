package main

import (
	"context"
	"encoding/json"
	"net/http"
	"net/http/httptest"
	"strings"
	"testing"
)

func runtimeProvider(adapter, family string) NeuroProvider {
	trust := "local"
	if family == "remote" { trust = "verified_remote" }
	return NeuroProvider{
		ID: "runtime.fixture", Family: family, Adapter: adapter, ModelID: "fixture-model",
		Modalities: []string{"text", "code", "image"},
		Capabilities: []string{"chat", "reasoning", "coding", "vision", "tool_call"},
		MaxContext: 32768, MaxOutput: 4096, Trust: trust, Lifecycle: "bound", Priority: 1,
	}
}

func runtimeRequest() NeuroCompletionRequest {
	request := runtimeLocalRequest()
	return request
}
func runtimeLocalProvider() NeuroProvider {
	return NeuroProvider{
		ID: "runtime.local", Family: "local", Adapter: "llama_cpp", ModelID: "local-model",
		Modalities: []string{"text", "code"},
		Capabilities: []string{"chat", "reasoning", "coding", "tool_call"},
		MaxContext: 32768, MaxOutput: 4096, Trust: "local", Lifecycle: "bound", Priority: 1,
	}
}

func runtimeLocalRequest() NeuroCompletionRequest {
	return NeuroCompletionRequest{
		Route: NeuroRequest{
			ID: "runtime-request-1", SessionID: "runtime-session-1", Task: "coding",
			Modalities: []string{"text", "code"}, InputTokens: 1200, OutputTokens: 900,
			Privacy: "local_only", ArtifactRefs: []string{}, Stream: false, DeadlineMS: 10000,
		},
		SystemInstruction: "Be precise.",
		Messages: []NeuroChatMessage{{Role: "user", Content: "Review this local change."}},
	}
}

func TestNeuroRuntimeLocalChatCompletions(t *testing.T) {
	server := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		if r.Method != http.MethodPost || r.URL.Path != "/v1/chat/completions" {
			t.Fatalf("unexpected request: %s %s", r.Method, r.URL.Path)
		}
		for _, name := range []string{"Authorization", "Proxy-Authorization", "X-Api-Key"} {
			if r.Header.Get(name) != "" {
				t.Fatalf("offline request unexpectedly contained %s", name)
			}
		}
		var payload map[string]any
		if err := json.NewDecoder(r.Body).Decode(&payload); err != nil {
			t.Fatal(err)
		}
		if payload["model"] != "local-model" || payload["max_tokens"] != float64(900) || payload["stream"] != false {
			t.Fatalf("local request budget or model missing: %#v", payload)
		}
		messages, ok := payload["messages"].([]any)
		if !ok || len(messages) != 2 {
			t.Fatalf("system instruction was not included: %#v", payload["messages"])
		}
		w.Header().Set("Content-Type", "application/json")
		_ = json.NewEncoder(w).Encode(map[string]any{
			"model": "local-model",
			"choices": []any{map[string]any{
				"finish_reason": "stop",
				"message": map[string]any{"content": "Local model is ready.", "tool_calls": []any{}},
			}},
			"usage": map[string]any{"prompt_tokens": 32, "completion_tokens": 8},
		})
	}))
	defer server.Close()

	provider := runtimeLocalProvider()
	runtime := &NeuroRuntime{
		Providers: []NeuroProvider{provider},
		Endpoints: map[string]NeuroEndpointConfig{provider.ID: {BaseURL: server.URL + "/v1"}},
	}
	result, err := runtime.Complete(context.Background(), runtimeLocalRequest())
	if err != nil {
		t.Fatal(err)
	}
	if result.Text != "Local model is ready." || result.ProviderID != provider.ID || result.ModelID != "local-model" {
		t.Fatalf("unexpected local completion: %+v", result)
	}
}

func TestNeuroRuntimeRejectsRemoteProvidersAndPrivacyModes(t *testing.T) {
	remote := runtimeLocalProvider()
	remote.ID = "remote.disabled"
	remote.Family = "remote"
	remote.Adapter = "openai_compatible"
	remote.Trust = "verified_remote"
	if _, err := (&NeuroRuntime{Providers: []NeuroProvider{remote}}).Complete(context.Background(), runtimeLocalRequest()); err == nil {
		t.Fatal("remote provider was admitted in strict offline mode")
	}
	request := runtimeLocalRequest()
	request.Route.Privacy = "remote_allowed"
	if _, err := (&NeuroRuntime{Providers: []NeuroProvider{runtimeLocalProvider()}}).Complete(context.Background(), request); err == nil {
		t.Fatal("remote_allowed privacy mode was accepted")
	}
}

func TestNeuroRuntimeRejectsRemoteEndpointAndDNSHostnames(t *testing.T) {
	provider := runtimeLocalProvider()
	for _, endpoint := range []string{
		"https://api.example.com/v1/chat/completions",
		"http://example.com/v1/chat/completions",
		"http://localhost:8765/v1/chat/completions",
		"http://127.0.0.1.evil/v1/chat/completions",
		"http://127.0.0.2:8765/v1/chat/completions",
		"http://127.0.0.1:65536/v1/chat/completions",
		"http://127.0.0.1:bad/v1/chat/completions",
		"http://127.0.0.1/v1/chat/completions?redirect=1",
		"http://user@127.0.0.1/v1/chat/completions",
	} {
		if _, err := neuroEndpointURL(provider, NeuroEndpointConfig{BaseURL: endpoint}); err == nil {
			t.Fatalf("unsafe local endpoint was accepted: %s", endpoint)
		}
	}
	if _, err := neuroEndpointURL(provider, NeuroEndpointConfig{}); err != nil {
		t.Fatalf("default DAK loopback endpoint was rejected: %v", err)
	}
}

func TestNeuroRuntimeRejectsCredentialsAndCustomResolvers(t *testing.T) {
	provider := runtimeLocalProvider()
	for _, config := range []NeuroEndpointConfig{
		{BaseURL: "http://127.0.0.1:8765/v1", CredentialEnv: "OPENAI_API_KEY"},
		{BaseURL: "http://127.0.0.1:8765/v1", AuthHeader: "Authorization", AuthScheme: "Bearer"},
		{BaseURL: "http://127.0.0.1:8765/v1", AllowedHosts: []string{"api.example.com"}},
	} {
		if _, err := neuroEndpointURL(provider, config); err == nil {
			t.Fatalf("credential/remote endpoint configuration was accepted: %+v", config)
		}
	}
	runtime := &NeuroRuntime{
		Providers: []NeuroProvider{provider},
		Endpoints: map[string]NeuroEndpointConfig{provider.ID: {BaseURL: "http://127.0.0.1:8765/v1"}},
		SecretResolver: func(context.Context, string) (string, error) { return "must-not-be-read", nil },
	}
	if _, err := runtime.Complete(context.Background(), runtimeLocalRequest()); err == nil || !strings.Contains(err.Error(), "disabled in strict offline mode") {
		t.Fatalf("custom secret resolver was not rejected: %v", err)
	}
}

func TestNeuroRuntimeRejectsRedirect(t *testing.T) {
	server := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		http.Redirect(w, r, "/v1/chat/completions", http.StatusTemporaryRedirect)
	}))
	defer server.Close()
	provider := runtimeLocalProvider()
	runtime := &NeuroRuntime{
		Providers: []NeuroProvider{provider},
		Endpoints: map[string]NeuroEndpointConfig{provider.ID: {BaseURL: server.URL}},
	}
	if _, err := runtime.Complete(context.Background(), runtimeLocalRequest()); err == nil || !strings.Contains(err.Error(), "redirects are disabled") {
		t.Fatalf("local redirect was not rejected: %v", err)
	}
}

func TestNeuroRuntimeExplicitlyRejectsUnimplementedModes(t *testing.T) {
	provider := runtimeLocalProvider()
	runtime := &NeuroRuntime{
		Providers: []NeuroProvider{provider},
		Endpoints: map[string]NeuroEndpointConfig{provider.ID: {BaseURL: "http://127.0.0.1:8765/v1"}},
	}
	request := runtimeLocalRequest()
	request.Route.Stream = true
	if _, err := runtime.Complete(context.Background(), request); err == nil || !strings.Contains(err.Error(), "streaming execution is not implemented") {
		t.Fatalf("streaming request was not rejected explicitly: %v", err)
	}
	request.Route.Stream = false
	request.Route.Modalities = []string{"text", "image"}
	request.Route.ArtifactRefs = []string{"local://images/sample.png"}
	if _, err := runtime.Complete(context.Background(), request); err == nil || !strings.Contains(err.Error(), "image inference is disabled until a qualified local vision adapter is installed") {
		t.Fatalf("multimodal request was not rejected until a local adapter is available: %v", err)
	}
}
