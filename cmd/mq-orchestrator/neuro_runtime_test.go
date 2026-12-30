package main

import (
	"context"
	"encoding/json"
	"net/http"
	"net/http/httptest"
	"os"
	"strings"
	"testing"
)

func runtimeProvider(adapter, family string) NeuroProvider {
	trust := "verified_remote"
	if family == "local" {
		trust = "local"
	}
	return NeuroProvider{
		ID: "runtime.test", Family: family, Adapter: adapter, ModelID: "test-model",
		Modalities: []string{"text", "code"},
		Capabilities: []string{"chat", "reasoning", "coding", "tool_call", "streaming"},
		MaxContext: 32768, MaxOutput: 4096, Trust: trust, Lifecycle: "bound", Priority: 1,
	}
}

func runtimeRequest() NeuroCompletionRequest {
	return NeuroCompletionRequest{
		Route: NeuroRequest{
			ID: "runtime-request-1", SessionID: "runtime-session-1", Task: "coding",
			Modalities: []string{"text", "code"}, InputTokens: 1200, OutputTokens: 900,
			Privacy: "remote_allowed", RequestedTools: []string{"run_tests"},
			ArtifactRefs: []string{}, Stream: false, DeadlineMS: 10000,
		},
		SystemInstruction: "Be precise.",
		Messages: []NeuroChatMessage{{Role: "user", Content: "Run the tests."}},
		Tools: []NeuroToolDefinition{{
			Name: "run_tests", Description: "Run a test suite.",
			Parameters: json.RawMessage(`{"type":"object","properties":{"target":{"type":"string"}},"required":["target"]}`),
		}},
	}
}

func testRuntime(provider NeuroProvider, endpoint string, client *http.Client) *NeuroRuntime {
	return &NeuroRuntime{
		Providers: []NeuroProvider{provider},
		Endpoints: map[string]NeuroEndpointConfig{
			provider.ID: {BaseURL: endpoint, AllowedHosts: []string{"127.0.0.1"}, CredentialEnv: "NEURO_TEST_TOKEN"},
		},
		Client: client,
		SecretResolver: func(_ context.Context, name string) (string, error) {
			if name != "NEURO_TEST_TOKEN" {
				return "", nil
			}
			return "test-secret", nil
		},
	}
}

func TestNeuroRuntimeOpenAIResponses(t *testing.T) {
	server := httptest.NewTLSServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		if r.Method != http.MethodPost || r.URL.Path != "/v1/responses" {
			t.Fatalf("unexpected request: %s %s", r.Method, r.URL.Path)
		}
		if r.Header.Get("Authorization") != "Bearer test-secret" {
			t.Fatal("Responses API credential header was not set")
		}
		var payload map[string]any
		if err := json.NewDecoder(r.Body).Decode(&payload); err != nil {
			t.Fatal(err)
		}
		if payload["store"] != false || payload["max_output_tokens"] != float64(900) {
			t.Fatalf("privacy or token budget missing: %#v", payload)
		}
		if payload["instructions"] != "Be precise." {
			t.Fatalf("system instruction missing: %#v", payload)
		}
		w.Header().Set("Content-Type", "application/json")
		_, _ = w.Write([]byte(`{
			"model":"gpt-test",
			"status":"completed",
			"output":[
				{"type":"message","content":[{"type":"output_text","text":"Tests are ready."}]},
				{"type":"function_call","call_id":"call-1","name":"run_tests","arguments":"{\"target\":\"all\"}"}
			],
			"usage":{"input_tokens":75,"output_tokens":14}
		}`))
	}))
	defer server.Close()

	provider := runtimeProvider("openai_responses", "remote")
	runtime := testRuntime(provider, server.URL+"/v1/responses", server.Client())
	result, err := runtime.Complete(context.Background(), runtimeRequest())
	if err != nil {
		t.Fatal(err)
	}
	if result.Text != "Tests are ready." || result.ModelID != "gpt-test" || result.ProviderID != provider.ID {
		t.Fatalf("unexpected completion: %+v", result)
	}
	if len(result.ToolCalls) != 1 || result.ToolCalls[0].Name != "run_tests" ||
		string(result.ToolCalls[0].Arguments) != `{"target":"all"}` {
		t.Fatalf("tool proposal was not normalized: %+v", result.ToolCalls)
	}
}

func TestNeuroRuntimeAnthropicMessages(t *testing.T) {
	server := httptest.NewTLSServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		if r.URL.Path != "/v1/messages" || r.Header.Get("x-api-key") != "test-secret" {
			t.Fatalf("unexpected Anthropic request: %s %q", r.URL.Path, r.Header.Get("x-api-key"))
		}
		if r.Header.Get("anthropic-version") != "2026-10-21" {
			t.Fatalf("wrong Anthropic API version: %q", r.Header.Get("anthropic-version"))
		}
		var payload map[string]any
		if err := json.NewDecoder(r.Body).Decode(&payload); err != nil {
			t.Fatal(err)
		}
		if payload["system"] != "Be precise." || payload["max_tokens"] != float64(900) {
			t.Fatalf("Anthropic system or token budget missing: %#v", payload)
		}
		messages, ok := payload["messages"].([]any)
		if !ok || len(messages) != 1 {
			t.Fatalf("Anthropic message history has unexpected shape: %#v", payload["messages"])
		}
		message, ok := messages[0].(map[string]any)
		if !ok || message["role"] != "user" || message["content"] != "Run the tests." {
			t.Fatalf("Anthropic message wire fields are invalid: %#v", messages[0])
		}
		w.Header().Set("Content-Type", "application/json")
		_, _ = w.Write([]byte(`{
			"model":"claude-test",
			"stop_reason":"tool_use",
			"content":[
				{"type":"text","text":"I will run the test suite."},
				{"type":"tool_use","id":"tool-1","name":"run_tests","input":{"target":"all"}}
			],
			"usage":{"input_tokens":80,"output_tokens":18}
		}`))
	}))
	defer server.Close()

	provider := runtimeProvider("anthropic_api", "remote")
	runtime := testRuntime(provider, server.URL+"/v1/messages", server.Client())
	result, err := runtime.Complete(context.Background(), runtimeRequest())
	if err != nil {
		t.Fatal(err)
	}
	if result.Text != "I will run the test suite." || result.FinishReason != "tool_use" {
		t.Fatalf("unexpected Anthropic response: %+v", result)
	}
	if len(result.ToolCalls) != 1 || string(result.ToolCalls[0].Arguments) != `{"target":"all"}` {
		t.Fatalf("Anthropic tool proposal was not normalized: %+v", result.ToolCalls)
	}
}

func TestNeuroRuntimeGeminiInteractions(t *testing.T) {
	server := httptest.NewTLSServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		if r.URL.Path != "/v1beta/interactions" || r.Header.Get("x-goog-api-key") != "test-secret" {
			t.Fatalf("unexpected Gemini request: %s", r.URL.Path)
		}
		var payload map[string]any
		if err := json.NewDecoder(r.Body).Decode(&payload); err != nil {
			t.Fatal(err)
		}
		if payload["store"] != false || payload["system_instruction"] != "Be precise." {
			t.Fatalf("Gemini stateless/system configuration missing: %#v", payload)
		}
		generation, ok := payload["generation_config"].(map[string]any)
		if !ok || generation["max_output_tokens"] != float64(900) {
			t.Fatalf("Gemini output budget missing: %#v", payload)
		}
		w.Header().Set("Content-Type", "application/json")
		_, _ = w.Write([]byte(`{
			"model":"gemini-test",
			"status":"completed",
			"steps":[
				{"type":"model_output","content":[{"type":"text","text":"Gemini response."}]},
				{"type":"function_call","id":"fc-1","name":"run_tests","arguments":{"target":"all"}}
			],
			"usage":{"total_input_tokens":81,"total_output_tokens":15}
		}`))
	}))
	defer server.Close()

	provider := runtimeProvider("gemini_api", "remote")
	runtime := testRuntime(provider, server.URL+"/v1beta/interactions", server.Client())
	result, err := runtime.Complete(context.Background(), runtimeRequest())
	if err != nil {
		t.Fatal(err)
	}
	if result.Text != "Gemini response." || result.ModelID != "gemini-test" || len(result.ToolCalls) != 1 {
		t.Fatalf("unexpected Gemini completion: %+v", result)
	}
}

func TestNeuroRuntimeLocalOpenAICompatibleProvider(t *testing.T) {
	server := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		if r.URL.Path != "/v1/chat/completions" {
			t.Fatalf("unexpected local endpoint: %s", r.URL.Path)
		}
		if r.Header.Get("Authorization") != "" {
			t.Fatal("local inference unexpectedly received a remote credential")
		}
		var payload map[string]any
		if err := json.NewDecoder(r.Body).Decode(&payload); err != nil {
			t.Fatal(err)
		}
		if payload["max_tokens"] != float64(900) || payload["stream"] != false {
			t.Fatalf("local request budget or stream mode missing: %#v", payload)
		}
		w.Header().Set("Content-Type", "application/json")
		_, _ = w.Write([]byte(`{
			"model":"local-qwen",
			"choices":[{"finish_reason":"stop","message":{"content":"Local model is ready.","tool_calls":[]}}],
			"usage":{"prompt_tokens":32,"completion_tokens":8}
		}`))
	}))
	defer server.Close()

	provider := runtimeProvider("ollama", "local")
	request := runtimeRequest()
	request.Route.Privacy = "local_only"
	request.Route.RequestedTools = nil
	request.Tools = nil
	runtime := &NeuroRuntime{
		Providers: []NeuroProvider{provider},
		Endpoints: map[string]NeuroEndpointConfig{provider.ID: {BaseURL: server.URL + "/v1/chat/completions"}},
	}
	result, err := runtime.Complete(context.Background(), request)
	if err != nil {
		t.Fatal(err)
	}
	if result.Text != "Local model is ready." || result.ProviderID != provider.ID {
		t.Fatalf("unexpected local completion: %+v", result)
	}
}

func TestNeuroRuntimeRejectsUnapprovedToolAndOversizedUsage(t *testing.T) {
	for _, response := range []string{
		`{"model":"gpt-test","status":"completed","output":[{"type":"function_call","call_id":"call-x","name":"write_project","arguments":"{}"}],"usage":{"input_tokens":1,"output_tokens":1}}`,
		`{"model":"gpt-test","status":"completed","output":[{"type":"message","content":[{"type":"output_text","text":"ok"}]}],"usage":{"input_tokens":1,"output_tokens":901}}`,
	} {
		server := httptest.NewTLSServer(http.HandlerFunc(func(w http.ResponseWriter, _ *http.Request) {
			w.Header().Set("Content-Type", "application/json")
			_, _ = w.Write([]byte(response))
		}))
		provider := runtimeProvider("openai_responses", "remote")
		runtime := testRuntime(provider, server.URL+"/v1/responses", server.Client())
		_, err := runtime.Complete(context.Background(), runtimeRequest())
		server.Close()
		if err == nil {
			t.Fatalf("unsafe provider response was accepted: %s", response)
		}
	}
}

func TestNeuroRuntimeRejectsRedirectAndMissingRemoteCredential(t *testing.T) {
	redirectServer := httptest.NewTLSServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		http.Redirect(w, r, "/other", http.StatusFound)
	}))
	defer redirectServer.Close()
	provider := runtimeProvider("openai_responses", "remote")
	runtime := testRuntime(provider, redirectServer.URL+"/v1/responses", redirectServer.Client())
	if _, err := runtime.Complete(context.Background(), runtimeRequest()); err == nil || !strings.Contains(err.Error(), "redirects are disabled") {
		t.Fatalf("redirect was not rejected: %v", err)
	}

	t.Setenv("NEURO_TEST_MISSING_TOKEN", "")
	runtime.Endpoints[provider.ID] = NeuroEndpointConfig{
		BaseURL: redirectServer.URL + "/v1/responses", CredentialEnv: "NEURO_TEST_MISSING_TOKEN",
		AllowedHosts: []string{"127.0.0.1"},
	}
	runtime.SecretResolver = nil
	_, err := runtime.Complete(context.Background(), runtimeRequest())
	if err == nil || !strings.Contains(err.Error(), "is not configured") {
		t.Fatalf("missing credential was not rejected: %v", err)
	}
}

func TestNeuroRuntimeRejectsUnsafeEndpointAndMalformedPrompt(t *testing.T) {
	provider := runtimeProvider("openai_responses", "remote")
	runtime := testRuntime(provider, "http://example.com/v1/responses", nil)
	if _, err := runtime.Complete(context.Background(), runtimeRequest()); err == nil {
		t.Fatal("unencrypted remote endpoint was accepted")
	}

	localProvider := runtimeProvider("ollama", "local")
	localRuntime := &NeuroRuntime{
		Providers: []NeuroProvider{localProvider},
		Endpoints: map[string]NeuroEndpointConfig{localProvider.ID: {BaseURL: "http://example.com/v1/chat/completions"}},
	}
	localRequest := runtimeRequest()
	localRequest.Route.Privacy = "local_only"
	localRequest.Route.RequestedTools = nil
	localRequest.Tools = nil
	if _, err := localRuntime.Complete(context.Background(), localRequest); err == nil {
		t.Fatal("non-loopback local endpoint was accepted")
	}

	localRuntime.Endpoints[localProvider.ID] = NeuroEndpointConfig{BaseURL: "http://127.0.0.1:11434/v1/chat/completions"}
	localRequest.Messages = []NeuroChatMessage{{Role: "assistant", Content: "not a latest user turn"}}
	if _, err := localRuntime.Complete(context.Background(), localRequest); err == nil {
		t.Fatal("assistant-only latest turn was accepted")
	}
}

func TestNeuroRuntimeCredentialReferenceIsNotValue(t *testing.T) {
	provider := runtimeProvider("anthropic_api", "remote")
	runtime := testRuntime(provider, "https://api.anthropic.com/v1/messages", nil)
	var requested string
	runtime.SecretResolver = func(_ context.Context, name string) (string, error) {
		requested = name
		return "key-from-host-secret-store", nil
	}
	if _, err := runtime.resolveCredential(context.Background(), provider, runtime.Endpoints[provider.ID]); err != nil {
		t.Fatal(err)
	}
	if requested != "NEURO_TEST_TOKEN" || os.Getenv(requested) == "key-from-host-secret-store" {
		t.Fatal("runtime did not resolve a credential reference through the host")
	}
}


func TestNeuroRouteAdmitsUnifiedRemoteProviderFamilies(t *testing.T) {
	request := runtimeRequest().Route
	for _, adapter := range []string{"openai_responses", "anthropic_api", "gemini_api", "qwen_api", "openai_compatible"} {
		provider := runtimeProvider(adapter, "remote")
		plan := NeuroRouteRequest([]NeuroProvider{provider}, request)
		if plan.Decision != "admit" || plan.Adapter != adapter {
			t.Fatalf("adapter %s was not admitted: %+v", adapter, plan)
		}
	}
}

func TestNeuroRuntimeEndpointNormalization(t *testing.T) {
	cases := []struct {
		adapter string
		baseURL string
		want    string
	}{
		{"anthropic_api", "https://api.anthropic.com/v1", "https://api.anthropic.com/v1/messages"},
		{"gemini_api", "https://generativelanguage.googleapis.com/v1beta", "https://generativelanguage.googleapis.com/v1beta/interactions"},
		{"openai_responses", "https://api.openai.com/v1", "https://api.openai.com/v1/responses"},
		{"qwen_api", "https://dashscope.example/compatible-mode/v1", "https://dashscope.example/compatible-mode/v1/responses"},
		{"gemini_api", "https://aiplatform.googleapis.com/v1/projects/p/locations/global/interactions", "https://aiplatform.googleapis.com/v1/projects/p/locations/global/interactions"},
	}
	for _, item := range cases {
		provider := runtimeProvider(item.adapter, "remote")
		allowedHosts := []string(nil)
		if item.adapter == "qwen_api" {
			allowedHosts = []string{"dashscope.example"}
		}
		endpoint, err := neuroEndpointURL(provider, NeuroEndpointConfig{BaseURL: item.baseURL, AllowedHosts: allowedHosts})
		if err != nil {
			t.Fatalf("%s: %v", item.adapter, err)
		}
		if endpoint.String() != item.want {
			t.Fatalf("%s endpoint mismatch: got %s, want %s", item.adapter, endpoint, item.want)
		}
	}
}

func TestNeuroRuntimeExplicitlyRejectsUnimplementedModes(t *testing.T) {
	provider := runtimeProvider("ollama", "local")
	runtime := &NeuroRuntime{
		Providers: []NeuroProvider{provider},
		Endpoints: map[string]NeuroEndpointConfig{provider.ID: {BaseURL: "http://127.0.0.1:11434/v1/chat/completions"}},
	}
	request := runtimeRequest()
	request.Route.Privacy = "local_only"
	request.Route.RequestedTools = nil
	request.Tools = nil
	request.Route.Stream = true
	if _, err := runtime.Complete(context.Background(), request); err == nil || !strings.Contains(err.Error(), "streaming execution is not implemented") {
		t.Fatalf("streaming request was not rejected explicitly: %v", err)
	}
	request.Route.Stream = false
	request.Route.Modalities = []string{"text", "audio"}
	request.Route.ArtifactRefs = []string{"local://assets/clip.wav"}
	if _, err := runtime.Complete(context.Background(), request); err == nil || !strings.Contains(err.Error(), "does not execute") {
		t.Fatalf("unimplemented audio mode was not rejected explicitly: %v", err)
	}
}

func TestNeuroRuntimeRejectsUnlistedHTTPSHost(t *testing.T) {
	provider := runtimeProvider("openai_responses", "remote")
	runtime := testRuntime(provider, "https://untrusted.example/v1/responses", nil)
	runtime.Endpoints[provider.ID] = NeuroEndpointConfig{
		BaseURL: "https://untrusted.example/v1/responses",
		CredentialEnv: "NEURO_TEST_TOKEN",
	}
	_, err := runtime.Complete(context.Background(), runtimeRequest())
	if err == nil || !strings.Contains(err.Error(), "is not allowlisted") {
		t.Fatalf("unlisted remote endpoint was accepted: %v", err)
	}
}
