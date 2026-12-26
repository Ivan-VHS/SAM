package main

import (
	"bytes"
	"context"
	"encoding/json"
	"errors"
	"fmt"
	"io"
	"net"
	"net/http"
	"net/url"
	"os"
	"regexp"
	"strings"
	"time"
)

const (
	defaultNeuroMaxResponseBytes int64 = 8 << 20
	maxNeuroPromptBytes                  = 4 << 20
	maxNeuroMessageCount                 = 256
	maxNeuroToolArgumentBytes            = 1 << 20
)

var neuroEnvironmentName = regexp.MustCompile(`^[A-Za-z_][A-Za-z0-9_]{0,127}$`)
var neuroToolName = regexp.MustCompile(`^[a-z][a-z0-9_]{0,63}$`)

// NeuroEndpointConfig contains endpoint metadata, never a credential value.
// CredentialEnv is resolved only by the trusted host at execution time.
type NeuroEndpointConfig struct {
	BaseURL        string
	AllowedHosts   []string
	CredentialEnv  string
	AuthHeader     string
	AuthScheme     string
	APIVersion     string
}

// NeuroChatMessage is the provider-independent conversation representation.
type NeuroChatMessage struct {
	Role    string `json:"role"`
	Content string `json:"content"`
	Images  []NeuroImageReference `json:"images,omitempty"`
	resolvedImages []NeuroResolvedImage
}

// NeuroToolDefinition is a host-approved tool schema. Model-produced calls
// remain proposals and are never executed by NeuroRuntime.
type NeuroToolDefinition struct {
	Name        string
	Description string
	Parameters  json.RawMessage
}

type NeuroCompletionRequest struct {
	Route             NeuroRequest
	SystemInstruction string
	Messages          []NeuroChatMessage
	Tools             []NeuroToolDefinition
}

type NeuroToolProposal struct {
	ID        string
	Name      string
	Arguments json.RawMessage
}

type NeuroCompletionResult struct {
	RequestID    string
	ProviderID   string
	ModelID      string
	Text         string
	FinishReason string
	InputTokens  int
	OutputTokens int
	ToolCalls    []NeuroToolProposal
}

// NeuroRuntime routes a request and executes exactly one configured provider.
// It never downloads model files, runs tools or writes conversation memory.
type NeuroRuntime struct {
	Providers        []NeuroProvider
	Endpoints        map[string]NeuroEndpointConfig
	Client           *http.Client
	SecretResolver   func(context.Context, string) (string, error)
	ArtifactResolver NeuroArtifactResolver
	RemoteMediaApprovalVerifier NeuroRemoteMediaApprovalVerifier
	MaxResponseBytes int64
}

type neuroWireResponse struct {
	result NeuroCompletionResult
}

// Complete performs route admission, a bounded provider call and response
// validation. The host retains ownership of persistence and tool execution.
func (runtime *NeuroRuntime) Complete(ctx context.Context, request NeuroCompletionRequest) (NeuroCompletionResult, error) {
	if runtime == nil {
		return NeuroCompletionResult{}, errors.New("neuro runtime is nil")
	}
	if ctx == nil {
		return NeuroCompletionResult{}, errors.New("request context is required")
	}
	if err := validateNeuroCompletionRequest(request); err != nil {
		return NeuroCompletionResult{}, err
	}

	plan := NeuroRouteRequest(runtime.Providers, request.Route)
	if plan.Decision != "admit" {
		return NeuroCompletionResult{}, fmt.Errorf("neuro request denied: %s", plan.Reason)
	}
	provider, ok := neuroProviderByID(runtime.Providers, plan.ProviderID)
	if !ok {
		return NeuroCompletionResult{}, errors.New("admitted provider disappeared from registry")
	}
	request, err = resolveNeuroImageReferences(ctx, request, runtime.ArtifactResolver)
	if err != nil {
		return NeuroCompletionResult{}, err
	}
	if provider.Family == "remote" && hasNeuroImages(request) {
		if request.Route.RemoteTransferApproval == "" || runtime.RemoteMediaApprovalVerifier == nil {
			return NeuroCompletionResult{}, errors.New("remote image inference requires an explicit host-verified transfer approval")
		}
		if err := runtime.RemoteMediaApprovalVerifier.VerifyRemoteMediaTransfer(
			ctx, request.Route.ID, provider.ID, request.Route.RemoteTransferApproval); err != nil {
			return NeuroCompletionResult{}, fmt.Errorf("remote media transfer approval failed: %w", err)
		}
	}

	endpointConfig := runtime.Endpoints[provider.ID]
	endpoint, err := neuroEndpointURL(provider, endpointConfig)
	if err != nil {
		return NeuroCompletionResult{}, err
	}
	credential, err := runtime.resolveCredential(ctx, provider, endpointConfig)
	if err != nil {
		return NeuroCompletionResult{}, err
	}

	deadline := time.Duration(request.Route.DeadlineMS) * time.Millisecond
	callCtx, cancel := context.WithTimeout(ctx, deadline)
	defer cancel()

	payload, headers, err := buildNeuroProviderRequest(provider, request, endpointConfig, credential)
	if err != nil {
		return NeuroCompletionResult{}, err
	}
	body, err := json.Marshal(payload)
	if err != nil {
		return NeuroCompletionResult{}, fmt.Errorf("encode provider request: %w", err)
	}
	httpRequest, err := http.NewRequestWithContext(callCtx, http.MethodPost, endpoint.String(), bytes.NewReader(body))
	if err != nil {
		return NeuroCompletionResult{}, fmt.Errorf("build provider request: %w", err)
	}
	httpRequest.Header.Set("Content-Type", "application/json")
	httpRequest.Header.Set("Accept", "application/json")
	for name, value := range headers {
		httpRequest.Header.Set(name, value)
	}

	client := runtime.httpClient()
	response, err := client.Do(httpRequest)
	if err != nil {
		if callCtx.Err() != nil {
			return NeuroCompletionResult{}, fmt.Errorf("provider request ended: %w", callCtx.Err())
		}
		return NeuroCompletionResult{}, fmt.Errorf("provider request failed: %w", err)
	}
	defer response.Body.Close()

	if response.StatusCode >= 300 && response.StatusCode < 400 {
		return NeuroCompletionResult{}, fmt.Errorf("provider redirects are disabled (HTTP %d)", response.StatusCode)
	}
	if response.StatusCode < 200 || response.StatusCode >= 300 {
		return NeuroCompletionResult{}, fmt.Errorf("provider returned HTTP %d", response.StatusCode)
	}
	maxBytes := runtime.MaxResponseBytes
	if maxBytes <= 0 || maxBytes > defaultNeuroMaxResponseBytes {
		maxBytes = defaultNeuroMaxResponseBytes
	}
	raw, err := io.ReadAll(io.LimitReader(response.Body, maxBytes+1))
	if err != nil {
		return NeuroCompletionResult{}, fmt.Errorf("read provider response: %w", err)
	}
	if int64(len(raw)) > maxBytes {
		return NeuroCompletionResult{}, fmt.Errorf("provider response exceeded %d bytes", maxBytes)
	}

	completion, err := parseNeuroProviderResponse(provider.Adapter, raw)
	if err != nil {
		return NeuroCompletionResult{}, err
	}
	completion.RequestID = request.Route.ID
	completion.ProviderID = provider.ID
	if completion.ModelID == "" {
		completion.ModelID = plan.ModelID
	}
	if err := validateNeuroCompletionResult(request, plan, completion); err != nil {
		return NeuroCompletionResult{}, err
	}
	return completion, nil
}

func (runtime *NeuroRuntime) httpClient() *http.Client {
	base := runtime.Client
	if base == nil {
		base = &http.Client{Timeout: 0}
	}
	clone := *base
	clone.CheckRedirect = func(_ *http.Request, _ []*http.Request) error {
		return http.ErrUseLastResponse
	}
	return &clone
}

func (runtime *NeuroRuntime) resolveCredential(ctx context.Context, provider NeuroProvider, config NeuroEndpointConfig) (string, error) {
	envName := strings.TrimSpace(config.CredentialEnv)
	if envName == "" {
		switch provider.Adapter {
		case "openai_responses":
			envName = "OPENAI_API_KEY"
		case "anthropic_api":
			envName = "ANTHROPIC_API_KEY"
		case "gemini_api":
			envName = "GEMINI_API_KEY"
		case "qwen_api":
			envName = "DASHSCOPE_API_KEY"
		case "openai_compatible":
			if provider.Family == "remote" {
				envName = "OPENAI_API_KEY"
			}
		}
	}
	if envName == "" {
		return "", nil
	}
	if !neuroEnvironmentName.MatchString(envName) {
		return "", errors.New("credential environment reference is invalid")
	}
	var value string
	var err error
	if runtime.SecretResolver != nil {
		value, err = runtime.SecretResolver(ctx, envName)
	} else {
		value = os.Getenv(envName)
	}
	if err != nil {
		return "", fmt.Errorf("resolve provider credential: %w", err)
	}
	if provider.Family == "remote" && strings.TrimSpace(value) == "" {
		return "", fmt.Errorf("credential %s is not configured", envName)
	}
	return strings.TrimSpace(value), nil
}

func validateNeuroCompletionRequest(request NeuroCompletionRequest) error {
	switch request.Route.Task {
	case "chat", "reasoning", "coding", "summarization", "vision":
	default:
		return errors.New("runtime v1 executes text chat, reasoning, coding, summarization and approved image vision only")
	}
	if request.Route.Stream {
		return errors.New("streaming execution is not implemented in runtime v1")
	}
	for _, modality := range request.Route.Modalities {
		if modality != "text" && modality != "code" && modality != "image" {
			return fmt.Errorf("runtime v1 does not execute %q input; use the dedicated project modality adapter", modality)
		}
	}
	if len(request.Messages) == 0 || len(request.Messages) > maxNeuroMessageCount {
		return errors.New("conversation must contain between 1 and 256 messages")
	}
	if len(request.SystemInstruction) > 64_000 {
		return errors.New("system instruction exceeds 64000 characters")
	}
	total := len(request.SystemInstruction)
	lastConversationRole := ""
	imageCount := 0
	imageModality := containsString(request.Route.Modalities, "image")
	for _, message := range request.Messages {
		if len(message.Images) > 0 {
			if message.Role != "user" || !imageModality {
				return errors.New("image assets are allowed only on user messages with image modality granted")
			}
			if len(message.Images) > maxNeuroImagesPerMessage {
				return errors.New("message exceeds the image attachment limit")
			}
			for _, image := range message.Images {
				if !containsString(request.Route.ArtifactRefs, image.AssetRef) {
					return errors.New("image asset must also be declared in the route artifact reference list")
				}
				if !strings.HasPrefix(image.AssetRef, "local://") || strings.Contains(image.AssetRef, "..") ||
					strings.ContainsAny(image.AssetRef, " \t\r\n") ||
					!localModelDigestPattern.MatchString(image.SHA256) ||
					!neuroAllowedImageMIME(image.MIMEType) {
					return errors.New("image asset reference, digest or MIME type is invalid")
				}
				imageCount++
			}
		}
		if message.Role != "user" && message.Role != "assistant" && message.Role != "system" && message.Role != "developer" {
			return fmt.Errorf("unsupported message role %q", message.Role)
		}
		if len(message.Content) > maxNeuroPromptBytes {
			return errors.New("one conversation message exceeds the 4 MiB limit")
		}
		total += len(message.Content)
		if total > maxNeuroPromptBytes {
			return errors.New("assembled prompt exceeds the 4 MiB limit")
		}
		if message.Role == "user" || message.Role == "assistant" {
			lastConversationRole = message.Role
		}
	}
	if lastConversationRole != "user" {
		return errors.New("the latest conversation message must be from the user")
	}
	if imageModality != (imageCount > 0) {
		return errors.New("image modality must have at least one declared local image asset and vice versa")
	}
	if imageCount > maxNeuroImagesPerRequest {
		return errors.New("request exceeds the total image attachment limit")
	}
	if request.Route.Task == "vision" && imageCount == 0 {
		return errors.New("vision task requires at least one image asset")
	}

	if len(request.Tools) > maxNeuroTools || len(request.Tools) != len(request.Route.RequestedTools) {
		return errors.New("tool definitions must exactly match the granted tool list")
	}
	granted := make(map[string]struct{}, len(request.Route.RequestedTools))
	for _, name := range request.Route.RequestedTools {
		granted[name] = struct{}{}
	}
	seen := make(map[string]struct{}, len(request.Tools))
	for _, tool := range request.Tools {
		if !neuroToolName.MatchString(tool.Name) || len(tool.Description) > 4096 || len(tool.Parameters) == 0 || len(tool.Parameters) > 64_000 {
			return errors.New("tool definition has an invalid name, description or parameter schema")
		}
		if _, ok := granted[tool.Name]; !ok {
			return fmt.Errorf("tool %q is not granted by the route request", tool.Name)
		}
		if _, duplicate := seen[tool.Name]; duplicate {
			return fmt.Errorf("tool %q is defined more than once", tool.Name)
		}
		seen[tool.Name] = struct{}{}
		var schema map[string]json.RawMessage
		if err := json.Unmarshal(tool.Parameters, &schema); err != nil {
			return fmt.Errorf("tool %q parameter schema is invalid JSON", tool.Name)
		}
		var schemaType string
		if err := json.Unmarshal(schema["type"], &schemaType); err != nil || schemaType != "object" {
			return fmt.Errorf("tool %q parameter schema must declare type object", tool.Name)
		}
	}
	for name := range granted {
		if _, ok := seen[name]; !ok {
			return fmt.Errorf("granted tool %q has no schema definition", name)
		}
	}
	return nil
}

func validateNeuroCompletionResult(request NeuroCompletionRequest, plan NeuroRoutePlan, result NeuroCompletionResult) error {
	if result.RequestID != request.Route.ID || result.ModelID == "" || result.ProviderID != plan.ProviderID {
		return errors.New("provider response identity does not match the admitted request")
	}
	if result.InputTokens < 0 || result.InputTokens > request.Route.InputTokens || result.OutputTokens < 0 || result.OutputTokens > request.Route.OutputTokens {
		return errors.New("provider response token usage is invalid or exceeds the requested output budget")
	}
	if len(result.Text) > 8<<20 || len(result.ToolCalls) > maxNeuroTools {
		return errors.New("provider response exceeds the supported output envelope")
	}
	if strings.TrimSpace(result.Text) == "" && len(result.ToolCalls) == 0 {
		return errors.New("provider returned neither text nor tool proposals")
	}
	granted := make(map[string]struct{}, len(request.Route.RequestedTools))
	for _, name := range request.Route.RequestedTools {
		granted[name] = struct{}{}
	}
	seen := make(map[string]struct{}, len(result.ToolCalls))
	for _, call := range result.ToolCalls {
		if _, ok := granted[call.Name]; !ok {
			return fmt.Errorf("provider proposed ungranted tool %q", call.Name)
		}
		if call.ID == "" || len(call.ID) > 128 || len(call.Arguments) == 0 || len(call.Arguments) > maxNeuroToolArgumentBytes || !json.Valid(call.Arguments) {
			return fmt.Errorf("provider returned invalid arguments for tool %q", call.Name)
		}
		var arguments map[string]json.RawMessage
		if err := json.Unmarshal(call.Arguments, &arguments); err != nil || arguments == nil {
			return fmt.Errorf("provider arguments for tool %q must be a JSON object", call.Name)
		}
		if _, duplicate := seen[call.ID]; duplicate {
			return errors.New("provider returned duplicate tool call identifiers")
		}
		seen[call.ID] = struct{}{}
	}
	return nil
}

func neuroProviderByID(providers []NeuroProvider, id string) (NeuroProvider, bool) {
	for _, provider := range providers {
		if provider.ID == id {
			return provider, true
		}
	}
	return NeuroProvider{}, false
}

func neuroEndpointURL(provider NeuroProvider, config NeuroEndpointConfig) (*url.URL, error) {
	base := strings.TrimSpace(config.BaseURL)
	if base == "" {
		switch provider.Adapter {
		case "openai_responses":
			base = "https://api.openai.com/v1/responses"
		case "anthropic_api":
			base = "https://api.anthropic.com/v1/messages"
		case "gemini_api":
			base = "https://generativelanguage.googleapis.com/v1beta/interactions"
		case "ollama":
			base = "http://127.0.0.1:11434/v1/chat/completions"
		default:
			return nil, fmt.Errorf("provider %s requires an explicit base URL", provider.ID)
		}
	}

	suffix := ""
	switch provider.Adapter {
	case "openai_responses", "qwen_api":
		suffix = "/responses"
	case "openai_compatible", "ollama", "llama_cpp":
		suffix = "/chat/completions"
	case "anthropic_api":
		suffix = "/v1/messages"
	case "gemini_api":
		suffix = "/v1beta/interactions"
	default:
		return nil, fmt.Errorf("provider adapter %q has no execution driver", provider.Adapter)
	}

	parsed, err := url.Parse(base)
	if err != nil || parsed.Hostname() == "" || parsed.User != nil || parsed.RawQuery != "" || parsed.Fragment != "" {
		return nil, errors.New("provider URL must contain only a valid scheme, host and path")
	}
	pathBeforeSuffix := strings.TrimRight(parsed.Path, "/")
	fullEndpoint := strings.HasSuffix(pathBeforeSuffix, suffix) ||
		(provider.Adapter == "gemini_api" && strings.HasSuffix(pathBeforeSuffix, "/interactions")) ||
		(provider.Adapter == "anthropic_api" && strings.HasSuffix(pathBeforeSuffix, "/messages"))
	if !fullEndpoint {
		path := pathBeforeSuffix
		switch {
		case path == "":
			path = suffix
		case suffix == "/v1/messages" && strings.HasSuffix(path, "/v1"):
			path += "/messages"
		case suffix == "/v1beta/interactions" && strings.HasSuffix(path, "/v1beta"):
			path += "/interactions"
		default:
			path += suffix
		}
		parsed.Path = path
	}

	if provider.Family == "local" {
		if parsed.Scheme != "http" && parsed.Scheme != "https" {
			return nil, errors.New("local model endpoint must use HTTP or HTTPS")
		}
		host := strings.ToLower(parsed.Hostname())
		ip := net.ParseIP(host)
		if host != "localhost" && (ip == nil || !ip.IsLoopback()) {
			return nil, errors.New("local model endpoint must resolve to loopback")
		}
	} else {
		if parsed.Scheme != "https" {
			return nil, errors.New("remote model endpoints must use HTTPS")
		}
		allowedHosts := config.AllowedHosts
		if len(allowedHosts) == 0 {
			allowedHosts = defaultNeuroAllowedHosts(provider.Adapter)
		}
		host := strings.ToLower(strings.TrimSuffix(parsed.Hostname(), "."))
		allowed := false
		for _, candidate := range allowedHosts {
			if strings.EqualFold(strings.TrimSuffix(strings.TrimSpace(candidate), "."), host) {
				allowed = true
				break
			}
		}
		if !allowed {
			return nil, fmt.Errorf("remote provider host %q is not allowlisted", host)
		}
	}
	return parsed, nil
}

func defaultNeuroAllowedHosts(adapter string) []string {
	switch adapter {
	case "openai_responses":
		return []string{"api.openai.com"}
	case "anthropic_api":
		return []string{"api.anthropic.com"}
	case "gemini_api":
		return []string{"generativelanguage.googleapis.com", "aiplatform.googleapis.com"}
	default:
		return nil
	}
}

func buildNeuroProviderRequest(provider NeuroProvider, request NeuroCompletionRequest, config NeuroEndpointConfig, credential string) (map[string]any, map[string]string, error) {
	instructions := strings.TrimSpace(request.SystemInstruction)
	messages := make([]NeuroChatMessage, 0, len(request.Messages))
	for _, message := range request.Messages {
		switch message.Role {
		case "system", "developer":
			if instructions != "" {
				instructions += "\n\n"
			}
			instructions += message.Content
		default:
			messages = append(messages, message)
		}
	}
	if len(instructions) > 64_000 {
		return nil, nil, errors.New("combined system instructions exceed 64000 characters")
	}

	headers := make(map[string]string)
	if credential != "" {
		header := config.AuthHeader
		scheme := config.AuthScheme
		if header == "" {
			switch provider.Adapter {
			case "anthropic_api":
				header = "x-api-key"
			case "gemini_api":
				header = "x-goog-api-key"
			default:
				header = "Authorization"
				if scheme == "" {
					scheme = "Bearer"
				}
			}
		}
		if strings.ContainsAny(header, "\r\n:") || strings.ContainsAny(scheme, "\r\n") || strings.ContainsAny(credential, "\r\n") {
			return nil, nil, errors.New("provider authentication header or value is invalid")
		}
		if scheme != "" {
			headers[header] = scheme + " " + credential
		} else {
			headers[header] = credential
		}
	}
	if provider.Adapter == "anthropic_api" {
		version := config.APIVersion
		if version == "" {
			version = "2026-10-21"
		}
		headers["anthropic-version"] = version
	}

	toolSchemas := make([]map[string]any, 0, len(request.Tools))
	for _, tool := range request.Tools {
		var parameters any
		if err := json.Unmarshal(tool.Parameters, &parameters); err != nil {
			return nil, nil, fmt.Errorf("decode tool %q schema: %w", tool.Name, err)
		}
		switch provider.Adapter {
		case "anthropic_api":
			toolSchemas = append(toolSchemas, map[string]any{
				"name": tool.Name, "description": tool.Description, "input_schema": parameters,
			})
		case "gemini_api":
			toolSchemas = append(toolSchemas, map[string]any{
				"type": "function", "name": tool.Name, "description": tool.Description, "parameters": parameters,
			})
		case "openai_responses", "qwen_api":
			toolSchemas = append(toolSchemas, map[string]any{
				"type": "function", "name": tool.Name, "description": tool.Description,
				"parameters": parameters, "strict": false,
			})
		default:
			toolSchemas = append(toolSchemas, map[string]any{
				"type": "function", "function": map[string]any{
					"name": tool.Name, "description": tool.Description, "parameters": parameters,
				},
			})
		}
	}

	switch provider.Adapter {
	case "openai_responses", "qwen_api":
		input := make([]map[string]any, 0, len(messages))
		for _, message := range messages {
			input = append(input, map[string]any{"role": message.Role, "content": neuroResponsesContent(message)})
		}
		payload := map[string]any{
			"model": provider.ModelID, "input": input,
			"max_output_tokens": request.Route.OutputTokens, "store": false,
		}
		if instructions != "" {
			payload["instructions"] = instructions
		}
		if len(toolSchemas) > 0 {
			payload["tools"] = toolSchemas
		}
		return payload, headers, nil

	case "openai_compatible", "ollama", "llama_cpp":
		wireMessages := make([]map[string]any, 0, len(messages)+1)
		if instructions != "" {
			wireMessages = append(wireMessages, map[string]any{"role": "system", "content": instructions})
		}
		for _, message := range messages {
			wireMessages = append(wireMessages, map[string]any{"role": message.Role, "content": neuroOpenAIChatContent(message)})
		}
		payload := map[string]any{
			"model": provider.ModelID, "messages": wireMessages,
			"max_tokens": request.Route.OutputTokens, "stream": false,
		}
		if len(toolSchemas) > 0 {
			payload["tools"] = toolSchemas
			payload["tool_choice"] = "auto"
		}
		return payload, headers, nil

	case "anthropic_api":
		anthropicMessages := make([]map[string]any, 0, len(messages))
		for _, message := range messages {
			anthropicMessages = append(anthropicMessages, map[string]any{
				"role": message.Role, "content": neuroAnthropicContent(message),
			})
		}
		payload := map[string]any{
			"model": provider.ModelID, "messages": anthropicMessages,
			"max_tokens": request.Route.OutputTokens,
		}
		if instructions != "" {
			payload["system"] = instructions
		}
		if len(toolSchemas) > 0 {
			payload["tools"] = toolSchemas
		}
		return payload, headers, nil

	case "gemini_api":
		input := make([]map[string]any, 0, len(messages))
		for _, message := range messages {
			stepType := "user_input"
			if message.Role == "assistant" {
				stepType = "model_output"
			}
			input = append(input, map[string]any{
				"type": stepType,
				"content": neuroGeminiContent(message),
			})
		}
		payload := map[string]any{
			"model": provider.ModelID, "input": input, "store": false, "stream": false,
			"generation_config": map[string]any{"max_output_tokens": request.Route.OutputTokens},
		}
		if instructions != "" {
			payload["system_instruction"] = instructions
		}
		if len(toolSchemas) > 0 {
			payload["tools"] = toolSchemas
		}
		return payload, headers, nil
	default:
		return nil, nil, fmt.Errorf("provider adapter %q has no request encoder", provider.Adapter)
	}
}

func parseNeuroProviderResponse(adapter string, raw []byte) (NeuroCompletionResult, error) {
	switch adapter {
	case "openai_responses", "qwen_api":
		return parseNeuroResponsesAPI(raw)
	case "openai_compatible", "ollama", "llama_cpp":
		return parseNeuroChatCompletions(raw)
	case "anthropic_api":
		return parseNeuroAnthropicMessages(raw)
	case "gemini_api":
		return parseNeuroGeminiInteractions(raw)
	default:
		return NeuroCompletionResult{}, fmt.Errorf("provider adapter %q has no response decoder", adapter)
	}
}

func parseNeuroResponsesAPI(raw []byte) (NeuroCompletionResult, error) {
	var document struct {
		Model   string            `json:"model"`
		Status  string            `json:"status"`
		Output  []json.RawMessage `json:"output"`
		OutputText string `json:"output_text"`
		Usage   struct {
			InputTokens  int `json:"input_tokens"`
			OutputTokens int `json:"output_tokens"`
		} `json:"usage"`
		IncompleteDetails struct {
			Reason string `json:"reason"`
		} `json:"incomplete_details"`
	}
	if err := json.Unmarshal(raw, &document); err != nil {
		return NeuroCompletionResult{}, fmt.Errorf("decode Responses API response: %w", err)
	}
	result := NeuroCompletionResult{
		ModelID: document.Model, InputTokens: document.Usage.InputTokens,
		OutputTokens: document.Usage.OutputTokens, FinishReason: document.Status, Text: document.OutputText,
	}
	if document.IncompleteDetails.Reason != "" {
		result.FinishReason = "incomplete:" + document.IncompleteDetails.Reason
	}
	for _, itemRaw := range document.Output {
		var item struct {
			Type      string            `json:"type"`
			CallID    string            `json:"call_id"`
			Name      string            `json:"name"`
			Arguments json.RawMessage   `json:"arguments"`
			Content   []struct {
				Type string `json:"type"`
				Text string `json:"text"`
			} `json:"content"`
		}
		if err := json.Unmarshal(itemRaw, &item); err != nil {
			return NeuroCompletionResult{}, errors.New("Responses API returned an invalid output item")
		}
		switch item.Type {
		case "message":
			for _, block := range item.Content {
				if block.Type == "output_text" || block.Type == "text" {
					result.Text += block.Text
				}
			}
		case "function_call":
			arguments, err := normalizeNeuroToolArguments(item.Arguments)
			if err != nil {
				return NeuroCompletionResult{}, err
			}
			result.ToolCalls = append(result.ToolCalls, NeuroToolProposal{
				ID: item.CallID, Name: item.Name, Arguments: arguments,
			})
		}
	}
	if result.FinishReason == "" {
		result.FinishReason = "completed"
	}
	return result, nil
}

func parseNeuroChatCompletions(raw []byte) (NeuroCompletionResult, error) {
	var document struct {
		Model   string `json:"model"`
		Choices []struct {
			FinishReason string `json:"finish_reason"`
			Message struct {
				Content any `json:"content"`
				ToolCalls []struct {
					ID       string `json:"id"`
					Type     string `json:"type"`
					Function struct {
						Name      string `json:"name"`
						Arguments string `json:"arguments"`
					} `json:"function"`
				} `json:"tool_calls"`
			} `json:"message"`
		} `json:"choices"`
		Usage struct {
			InputTokens  int `json:"prompt_tokens"`
			OutputTokens int `json:"completion_tokens"`
		} `json:"usage"`
	}
	if err := json.Unmarshal(raw, &document); err != nil {
		return NeuroCompletionResult{}, fmt.Errorf("decode Chat Completions response: %w", err)
	}
	if len(document.Choices) == 0 {
		return NeuroCompletionResult{}, errors.New("Chat Completions response contains no choices")
	}
	result := NeuroCompletionResult{
		ModelID: document.Model, InputTokens: document.Usage.InputTokens,
		OutputTokens: document.Usage.OutputTokens, FinishReason: document.Choices[0].FinishReason,
	}
	switch content := document.Choices[0].Message.Content.(type) {
	case string:
		result.Text = content
	case []any:
		for _, part := range content {
			if item, ok := part.(map[string]any); ok {
				if text, ok := item["text"].(string); ok {
					result.Text += text
				}
			}
		}
	case nil:
	default:
		return NeuroCompletionResult{}, errors.New("Chat Completions content has an unsupported shape")
	}
	for _, call := range document.Choices[0].Message.ToolCalls {
		arguments, err := normalizeNeuroToolArguments(json.RawMessage(call.Function.Arguments))
		if err != nil {
			return NeuroCompletionResult{}, err
		}
		result.ToolCalls = append(result.ToolCalls, NeuroToolProposal{
			ID: call.ID, Name: call.Function.Name, Arguments: arguments,
		})
	}
	return result, nil
}

func parseNeuroAnthropicMessages(raw []byte) (NeuroCompletionResult, error) {
	var document struct {
		Model      string `json:"model"`
		StopReason string `json:"stop_reason"`
		Content    []struct {
			Type  string          `json:"type"`
			Text  string          `json:"text"`
			ID    string          `json:"id"`
			Name  string          `json:"name"`
			Input json.RawMessage `json:"input"`
		} `json:"content"`
		Usage struct {
			InputTokens  int `json:"input_tokens"`
			OutputTokens int `json:"output_tokens"`
		} `json:"usage"`
	}
	if err := json.Unmarshal(raw, &document); err != nil {
		return NeuroCompletionResult{}, fmt.Errorf("decode Anthropic Messages response: %w", err)
	}
	result := NeuroCompletionResult{
		ModelID: document.Model, InputTokens: document.Usage.InputTokens,
		OutputTokens: document.Usage.OutputTokens, FinishReason: document.StopReason,
	}
	for _, block := range document.Content {
		switch block.Type {
		case "text":
			result.Text += block.Text
		case "tool_use":
			arguments, err := normalizeNeuroToolArguments(block.Input)
			if err != nil {
				return NeuroCompletionResult{}, err
			}
			result.ToolCalls = append(result.ToolCalls, NeuroToolProposal{
				ID: block.ID, Name: block.Name, Arguments: arguments,
			})
		}
	}
	return result, nil
}

func parseNeuroGeminiInteractions(raw []byte) (NeuroCompletionResult, error) {
	var document struct {
		Model  string `json:"model"`
		Status string `json:"status"`
		Steps  []struct {
			Type      string          `json:"type"`
			ID        string          `json:"id"`
			Name      string          `json:"name"`
			Arguments json.RawMessage `json:"arguments"`
			Content   []struct {
				Type string `json:"type"`
				Text string `json:"text"`
			} `json:"content"`
		} `json:"steps"`
		Usage struct {
			InputTokens  int `json:"total_input_tokens"`
			OutputTokens int `json:"total_output_tokens"`
		} `json:"usage"`
	}
	if err := json.Unmarshal(raw, &document); err != nil {
		return NeuroCompletionResult{}, fmt.Errorf("decode Gemini Interactions response: %w", err)
	}
	result := NeuroCompletionResult{
		ModelID: document.Model, InputTokens: document.Usage.InputTokens,
		OutputTokens: document.Usage.OutputTokens, FinishReason: document.Status,
	}
	for _, step := range document.Steps {
		switch step.Type {
		case "model_output":
			for _, block := range step.Content {
				if block.Type == "text" {
					result.Text += block.Text
				}
			}
		case "function_call":
			arguments, err := normalizeNeuroToolArguments(step.Arguments)
			if err != nil {
				return NeuroCompletionResult{}, err
			}
			result.ToolCalls = append(result.ToolCalls, NeuroToolProposal{
				ID: step.ID, Name: step.Name, Arguments: arguments,
			})
		}
	}
	return result, nil
}

func normalizeNeuroToolArguments(raw json.RawMessage) (json.RawMessage, error) {
	if len(raw) == 0 || string(raw) == "null" {
		return nil, errors.New("provider returned empty tool arguments")
	}
	var encoded string
	if err := json.Unmarshal(raw, &encoded); err == nil {
		raw = json.RawMessage(encoded)
	}
	if !json.Valid(raw) {
		return nil, errors.New("provider returned malformed tool arguments")
	}
	var object map[string]json.RawMessage
	if err := json.Unmarshal(raw, &object); err != nil || object == nil {
		return nil, errors.New("provider tool arguments must be a JSON object")
	}
	return append(json.RawMessage(nil), raw...), nil
}
