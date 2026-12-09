package main

import "testing"

func localProvider() NeuroProvider {
	return NeuroProvider{
		ID: "local.rvoid", Family: "local", Adapter: "llama_cpp", ModelID: "rvoid.base.v1",
		Modalities: []string{"text", "code"},
		Capabilities: []string{"chat", "reasoning", "coding", "tool_call", "streaming", "long_context"},
		MaxContext: 32768, MaxOutput: 8192, Trust: "local", Lifecycle: "bound", Priority: 10,
	}
}

func remoteProvider() NeuroProvider {
	return NeuroProvider{
		ID: "remote.compat", Family: "remote", Adapter: "openai_compatible", ModelID: "remote.general.v1",
		Modalities: []string{"text", "code"},
		Capabilities: []string{"chat", "reasoning", "coding", "tool_call", "streaming"},
		MaxContext: 65536, MaxOutput: 8192, Trust: "verified_remote", Lifecycle: "bound", Priority: 20,
	}
}

func validNeuroRequest() NeuroRequest {
	return NeuroRequest{
		ID: "req-1", SessionID: "session-1", Task: "coding",
		Modalities: []string{"text", "code"}, InputTokens: 1200, OutputTokens: 1000,
		Privacy: "local_only", RequestedTools: []string{"run_tests"},
		ArtifactRefs: []string{}, Stream: true, DeadlineMS: 30000,
	}
}

func TestNeuroRouteLocalOnlyNeverSelectsRemote(t *testing.T) {
	request := validNeuroRequest()
	plan := NeuroRouteRequest([]NeuroProvider{remoteProvider(), localProvider()}, request)
	if plan.Decision != "admit" || plan.ProviderID != "local.rvoid" || !plan.HostAdapterRequired {
		t.Fatalf("unexpected local route: %+v", plan)
	}
	if got := NeuroRouteRequest([]NeuroProvider{remoteProvider()}, request); got.Decision != "deny" {
		t.Fatalf("remote-only registry must be denied for local_only: %+v", got)
	}
}

func TestNeuroRouteRequiresBoundVerifiedProvider(t *testing.T) {
	provider := remoteProvider()
	provider.Lifecycle = "validated"
	request := validNeuroRequest()
	request.Privacy = "remote_allowed"
	if got := NeuroRouteRequest([]NeuroProvider{provider}, request); got.Decision != "deny" {
		t.Fatalf("unbound provider must not be admitted: %+v", got)
	}
	provider.Lifecycle = "bound"
	provider.Trust = "untrusted_remote"
	if got := NeuroRouteRequest([]NeuroProvider{provider}, request); got.Decision != "deny" {
		t.Fatalf("untrusted provider must not receive prompts: %+v", got)
	}
}

func TestNeuroRouteStablePriorityAndCapabilityFiltering(t *testing.T) {
	request := validNeuroRequest()
	first := localProvider()
	first.ID = "local.first"
	first.Priority = 8
	second := localProvider()
	second.ID = "local.second"
	second.Priority = 8
	plan := NeuroRouteRequest([]NeuroProvider{first, second}, request)
	if plan.ProviderID != "local.first" {
		t.Fatalf("equal priorities must preserve registry order: %+v", plan)
	}
	second = localProvider()
	second.ID = "local.other"
	second.Priority = 1
	second.Capabilities = []string{"chat"}
	plan = NeuroRouteRequest([]NeuroProvider{second, first}, request)
	if plan.ProviderID != "local.first" {
		t.Fatalf("provider lacking coding/tool capability must be skipped: %+v", plan)
	}
}

func TestNeuroRouteRejectsInvalidBudgetAndMultimodalWithoutArtifact(t *testing.T) {
	request := validNeuroRequest()
	request.InputTokens = 1_048_000
	request.OutputTokens = 1000
	if got := NeuroRouteRequest([]NeuroProvider{localProvider()}, request); got.Decision != "deny" {
		t.Fatalf("over-limit context must be rejected: %+v", got)
	}
	request = validNeuroRequest()
	request.Modalities = []string{"text", "image"}
	if got := NeuroRouteRequest([]NeuroProvider{localProvider()}, request); got.Decision != "deny" {
		t.Fatalf("multimodal request without artifact ref must be rejected: %+v", got)
	}
}

func TestNeuroResponseEnvelopeAndToolGrant(t *testing.T) {
	request := validNeuroRequest()
	plan := NeuroRouteRequest([]NeuroProvider{localProvider()}, request)
	response := NeuroResponse{
		RequestID: request.ID, ModelID: plan.ModelID, InputTokens: 1100, OutputTokens: 500,
		Citations: []string{}, ToolCalls: []string{"run_tests"}, SafetyState: "clear",
	}
	if err := ValidateNeuroResponse(request, plan, response); err != nil {
		t.Fatalf("valid response rejected: %v", err)
	}
	response.ToolCalls = []string{"write_project"}
	if err := ValidateNeuroResponse(request, plan, response); err == nil {
		t.Fatal("ungranted tool proposal must be rejected")
	}
	response.ToolCalls = nil
	response.OutputTokens = request.OutputTokens + 1
	if err := ValidateNeuroResponse(request, plan, response); err == nil {
		t.Fatal("response exceeding the token budget must be rejected")
	}
}
