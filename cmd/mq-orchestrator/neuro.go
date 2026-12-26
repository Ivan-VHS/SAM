package main

import (
	"fmt"
	"strings"
)

const (
	maxNeuroProviders = 64
	maxNeuroContext   = 1_048_576
	maxNeuroOutput    = 65_536
	maxNeuroArtifacts = 32
	maxNeuroTools     = 32
)

type NeuroProvider struct {
	ID             string
	Family         string
	Adapter        string
	ModelID        string
	Modalities     []string
	Capabilities   []string
	MaxContext     int
	MaxOutput      int
	Trust          string
	Lifecycle      string
	Priority       int
}

type NeuroRequest struct {
	ID            string
	SessionID     string
	Task          string
	Modalities    []string
	InputTokens   int
	OutputTokens  int
	Privacy       string
	RemoteTransferApproval string
	RequestedTools []string
	ArtifactRefs  []string
	Stream        bool
	DeadlineMS    int
}

type NeuroRoutePlan struct {
	Decision            string
	Reason              string
	ProviderID          string
	ModelID             string
	Adapter             string
	HostAdapterRequired bool
}

type NeuroResponse struct {
	RequestID    string
	ModelID      string
	InputTokens  int
	OutputTokens int
	Citations    []string
	ToolCalls    []string
	SafetyState  string
}

// NeuroRouteRequest is deterministic: lower priority wins; equal priorities
// preserve registry order. Planning never invokes the provider.
func NeuroRouteRequest(providers []NeuroProvider, request NeuroRequest) NeuroRoutePlan {
	deny := func(reason string) NeuroRoutePlan {
		return NeuroRoutePlan{Decision: "deny", Reason: reason}
	}
	if request.ID == "" || len(request.ID) > 96 || request.SessionID == "" || len(request.SessionID) > 96 {
		return deny("request and session identifiers are required and bounded")
	}
	if !containsString([]string{"chat", "reasoning", "coding", "vision", "audio", "video", "search", "agent", "embedding", "reranking", "summarization"}, request.Task) {
		return deny("unsupported task")
	}
	if len(request.Modalities) == 0 || hasDuplicateOrUnknown(request.Modalities, []string{"text", "image", "audio", "video", "document", "code"}, 6) {
		return deny("invalid modalities")
	}
	if request.InputTokens < 0 || request.InputTokens > maxNeuroContext ||
		request.OutputTokens < 1 || request.OutputTokens > maxNeuroOutput ||
		request.InputTokens+request.OutputTokens > maxNeuroContext {
		return deny("token budget is outside the supported envelope")
	}
	if request.Privacy != "local_only" && request.Privacy != "remote_allowed" {
		return deny("privacy mode must be local_only or remote_allowed")
	}
	if hasDuplicateOrUnknown(request.RequestedTools, []string{"web_search", "file_search", "read_project", "run_tests", "write_project", "image_generation", "audio_transcription"}, maxNeuroTools) {
		return deny("requested tools are invalid or duplicated")
	}
	if len(request.ArtifactRefs) > maxNeuroArtifacts || hasDuplicates(request.ArtifactRefs) {
		return deny("artifact references are invalid or duplicated")
	}
	for _, ref := range request.ArtifactRefs {
		if !validOpaqueArtifactRef(ref) {
			return deny("artifact references must be opaque local or asset handles")
		}
	}
	for _, modality := range request.Modalities {
		if modality != "text" && modality != "code" && len(request.ArtifactRefs) == 0 {
			return deny("non-text input requires an opaque artifact reference")
		}
	}
	if request.DeadlineMS < 100 || request.DeadlineMS > 600_000 {
		return deny("deadline must be in 100..600000 milliseconds")
	}
	if len(providers) == 0 || len(providers) > maxNeuroProviders {
		return deny("provider count must be in 1..64")
	}

	seen := make(map[string]struct{}, len(providers))
	requiredCapability := taskCapability(request.Task)
	bestIndex := -1
	bestPriority := 101
	for index, provider := range providers {
		if provider.ID == "" || len(provider.ID) > 96 || provider.ModelID == "" ||
			len(provider.ModelID) > 128 || provider.Adapter == "" {
			return deny("provider identifiers are incomplete or exceed their limits")
		}
		if len(provider.Modalities) == 0 ||
			hasDuplicateOrUnknown(provider.Modalities, []string{"text", "image", "audio", "video", "document", "code"}, 6) {
			return deny("provider modality declaration is invalid")
		}
		if len(provider.Capabilities) == 0 ||
			hasDuplicateOrUnknown(provider.Capabilities, []string{"chat", "reasoning", "coding", "vision", "audio_input", "audio_output", "video", "web_search", "tool_call", "json_mode", "streaming", "long_context", "embeddings", "reranking"}, 14) {
			return deny("provider capability declaration is invalid")
		}
		if _, exists := seen[provider.ID]; exists {
			return deny("provider identifiers must be unique")
		}
		seen[provider.ID] = struct{}{}
		if provider.Priority < 0 || provider.Priority > 100 ||
			provider.MaxContext < 1 || provider.MaxContext > maxNeuroContext ||
			provider.MaxOutput < 1 || provider.MaxOutput > maxNeuroOutput ||
			provider.MaxOutput > provider.MaxContext {
			return deny("provider limits or priority are invalid")
		}
		if provider.Lifecycle != "contract_only" && provider.Lifecycle != "validated" &&
			provider.Lifecycle != "bound" && provider.Lifecycle != "disabled" {
			return deny("provider lifecycle state is invalid")
		}
		if provider.Family != "local" && provider.Family != "remote" {
			return deny("provider family must be local or remote")
		}
		if provider.Family == "local" && provider.Trust != "local" {
			return deny("local provider must carry local trust")
		}
		if provider.Family == "remote" && provider.Trust != "verified_remote" && provider.Trust != "untrusted_remote" {
			return deny("remote trust state is invalid")
		}
		if !adapterMatchesFamily(provider.Adapter, provider.Family) {
			return deny("provider adapter and family do not match")
		}

		if provider.Lifecycle != "bound" || provider.Priority >= bestPriority ||
			!containsString(provider.Capabilities, requiredCapability) ||
			!containsAll(provider.Modalities, request.Modalities) ||
			request.InputTokens+request.OutputTokens > provider.MaxContext ||
			request.OutputTokens > provider.MaxOutput ||
			(request.Privacy == "local_only" && provider.Family != "local") ||
			(request.Privacy == "remote_allowed" && provider.Family == "remote" && provider.Trust != "verified_remote") ||
			(len(request.RequestedTools) > 0 && !containsString(provider.Capabilities, "tool_call")) ||
			(request.Stream && !containsString(provider.Capabilities, "streaming")) ||
			(request.InputTokens > 32_768 && !containsString(provider.Capabilities, "long_context")) {
			continue
		}
		bestIndex = index
		bestPriority = provider.Priority
	}

	if bestIndex < 0 {
		return deny("no bound provider satisfies task, modality, privacy and budget constraints")
	}
	selected := providers[bestIndex]
	return NeuroRoutePlan{
		Decision: "admit", Reason: "route planned; host adapter required",
		ProviderID: selected.ID, ModelID: selected.ModelID, Adapter: selected.Adapter,
		HostAdapterRequired: true,
	}
}

// ValidateNeuroResponse validates only the response envelope. Tool calls remain
// proposals and are never executed by this validator.
func ValidateNeuroResponse(request NeuroRequest, plan NeuroRoutePlan, response NeuroResponse) error {
	if plan.Decision != "admit" || !plan.HostAdapterRequired {
		return fmt.Errorf("response cannot be accepted without an admitted host route")
	}
	if response.RequestID != request.ID || response.ModelID != plan.ModelID {
		return fmt.Errorf("response identity does not match request and route")
	}
	if response.InputTokens < 0 || response.InputTokens > request.InputTokens ||
		response.OutputTokens < 0 || response.OutputTokens > request.OutputTokens {
		return fmt.Errorf("response token usage exceeds the request budget")
	}
	if len(response.Citations) > 256 || len(response.ToolCalls) > maxNeuroTools {
		return fmt.Errorf("response envelope exceeds collection limits")
	}
	if response.SafetyState != "clear" {
		return fmt.Errorf("response is held by the safety state")
	}
	allowedTools := make(map[string]struct{}, len(request.RequestedTools))
	for _, tool := range request.RequestedTools {
		allowedTools[tool] = struct{}{}
	}
	for _, call := range response.ToolCalls {
		if _, ok := allowedTools[call]; !ok {
			return fmt.Errorf("response proposes an ungranted tool: %s", call)
		}
	}
	return nil
}

func taskCapability(task string) string {
	switch task {
	case "chat", "summarization":
		return "chat"
	case "reasoning":
		return "reasoning"
	case "coding":
		return "coding"
	case "vision":
		return "vision"
	case "audio":
		return "audio_input"
	case "video":
		return "video"
	case "search":
		return "web_search"
	case "agent":
		return "tool_call"
	case "embedding":
		return "embeddings"
	case "reranking":
		return "reranking"
	default:
		return ""
	}
}

func adapterMatchesFamily(adapter, family string) bool {
	switch adapter {
	case "ollama", "llama_cpp":
		return family == "local"
	case "openai_compatible", "openai_responses", "anthropic_api", "gemini_api", "qwen_api":
		return family == "remote"
	default:
		return false
	}
}

func hasDuplicateOrUnknown(values, allowed []string, maximum int) bool {
	if len(values) > maximum { return true }
	seen := make(map[string]struct{}, len(values))
	for _, value := range values {
		if value == "" || !containsString(allowed, value) { return true }
		if _, ok := seen[value]; ok { return true }
		seen[value] = struct{}{}
	}
	return false
}

func validOpaqueArtifactRef(ref string) bool {
	if ref == "" || len(ref) > 512 || strings.ContainsAny(ref, " \t\r\n") {
		return false
	}
	var payload string
	if strings.HasPrefix(ref, "asset:") {
		payload = strings.TrimPrefix(ref, "asset:")
	} else if strings.HasPrefix(ref, "local://") {
		payload = strings.TrimPrefix(ref, "local://")
	} else {
		return false
	}
	if payload == "" || strings.HasPrefix(payload, "/") {
		return false
	}
	for _, part := range strings.Split(ref, "/") {
		if part == ".." {
			return false
		}
	}
	return true
}

func hasDuplicates(values []string) bool {
	seen := make(map[string]struct{}, len(values))
	for _, value := range values {
		if value == "" { return true }
		if _, ok := seen[value]; ok { return true }
		seen[value] = struct{}{}
	}
	return false
}

func containsString(values []string, target string) bool {
	for _, value := range values {
		if value == target { return true }
	}
	return false
}

func containsAll(values, required []string) bool {
	for _, value := range required {
		if !containsString(values, value) { return false }
	}
	return true
}

