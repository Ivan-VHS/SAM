package main

import (
	"context"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"errors"
	"fmt"
	"math"
	"regexp"
	"strings"
	"sync"
	"time"
)

const (
	maxAgentToolPolicies = 64
	maxAgentToolCalls = 32
	maxAgentToolReceipts = 10_000
	maxAgentToolSchemaBytes = 64 << 10
	maxAgentToolOutputBytes = 1 << 20
	maxAgentToolDuration = 2 * time.Minute
)

var agentIdempotencyPattern = regexp.MustCompile("^[A-Za-z0-9][A-Za-z0-9._:-]{0,191}$")

type AgentToolPolicy struct {
	Name               string
	Capability         string
	Description        string
	ParameterSchema    json.RawMessage
	RequiresApproval   bool
	NetworkAllowed     bool
	FilesystemScopes   []string
	MaximumDuration    time.Duration
	MaximumOutputBytes int64
	MaximumMemoryBytes int64
}

type AgentToolApprovalVerifier interface {
	VerifyToolApproval(context.Context, string, string, string) error
}

// AgentToolSandbox is implemented by a trusted host adapter that can create
// OS-level process/container restrictions. The scheduler never runs commands.
type AgentToolSandbox interface {
	ExecuteIsolated(context.Context, AgentSandboxRequest) ([]byte, error)
}

type AgentSandboxRequest struct {
	RequestID          string
	ToolCallID         string
	IdempotencyKey     string
	ToolName           string
	Capability         string
	Arguments          json.RawMessage
	FilesystemScopes   []string
	NetworkAllowed     bool
	MaximumOutputBytes int64
	MaximumMemoryBytes int64
}

type AgentToolProposal struct {
	RequestID      string
	CallID         string
	Name           string
	Arguments      json.RawMessage
	Capability     string
	ApprovalRef    string
	IdempotencyKey string
}

type AgentToolReceipt struct {
	RequestID       string
	CallID          string
	IdempotencyKey  string
	ToolName        string
	InputFingerprint string
	Status          string
	OutputSHA256    string
	OutputBytes     int64
	StartedAt       time.Time
	CompletedAt     time.Time
	ErrorCode       string
	Output           []byte // Untrusted sandbox output; validate before feeding it back to a model.
}

type agentToolFlight struct {
	fingerprint string
	done chan struct{}
	receipt AgentToolReceipt
	err error
}

type AgentToolScheduler struct {
	policies  map[string]AgentToolPolicy
	sandbox   AgentToolSandbox
	approvals AgentToolApprovalVerifier
	semaphore chan struct{}
	mu        sync.Mutex
	receipts  map[string]AgentToolReceipt
	flights   map[string]*agentToolFlight
}

func NewAgentToolScheduler(policies []AgentToolPolicy, sandbox AgentToolSandbox,
	approvals AgentToolApprovalVerifier, maximumConcurrency int) (*AgentToolScheduler, error) {
	if sandbox == nil {
		return nil, errors.New("a host-provided isolated tool sandbox is required")
	}
	if maximumConcurrency < 1 || maximumConcurrency > 16 {
		return nil, errors.New("tool concurrency must be in 1..16")
	}
	if len(policies) == 0 || len(policies) > maxAgentToolPolicies {
		return nil, errors.New("tool policy count must be in 1..64")
	}
	registered := make(map[string]AgentToolPolicy, len(policies))
	for _, policy := range policies {
		if !neuroToolName.MatchString(policy.Name) || policy.Capability == "" ||
			len(policy.Capability) > 96 || len(policy.Description) > 4096 ||
			len(policy.ParameterSchema) == 0 || len(policy.ParameterSchema) > maxAgentToolSchemaBytes {
			return nil, fmt.Errorf("tool policy %q has an invalid identity, description or schema", policy.Name)
		}
		if _, exists := registered[policy.Name]; exists {
			return nil, fmt.Errorf("tool policy %q is duplicated", policy.Name)
		}
		if policy.MaximumDuration <= 0 || policy.MaximumDuration > maxAgentToolDuration ||
			policy.MaximumOutputBytes < 1 || policy.MaximumOutputBytes > maxAgentToolOutputBytes ||
			policy.MaximumMemoryBytes < 1<<20 || policy.MaximumMemoryBytes > 512<<20 {
			return nil, fmt.Errorf("tool policy %q has invalid resource limits", policy.Name)
		}
		if policy.RequiresApproval && approvals == nil {
			return nil, fmt.Errorf("tool policy %q requires an approval verifier", policy.Name)
		}
		if len(policy.FilesystemScopes) > 16 {
			return nil, fmt.Errorf("tool policy %q has too many filesystem scopes", policy.Name)
		}
		for _, scope := range policy.FilesystemScopes {
			if !strings.HasPrefix(scope, "local://") || strings.Contains(scope, "..") || len(scope) > 512 {
				return nil, fmt.Errorf("tool policy %q has an invalid filesystem scope", policy.Name)
			}
		}
		schema, err := decodeToolSchemaObject(policy.ParameterSchema)
		if err != nil {
			return nil, fmt.Errorf("tool policy %q has invalid JSON Schema: %w", policy.Name, err)
		}
		if err := validateToolSchemaDefinition(schema, 0); err != nil {
			return nil, fmt.Errorf("tool policy %q has an unsupported parameter schema: %w", policy.Name, err)
		}
		policy.ParameterSchema = append(json.RawMessage(nil), policy.ParameterSchema...)
		policy.FilesystemScopes = append([]string(nil), policy.FilesystemScopes...)
		registered[policy.Name] = policy
	}
	return &AgentToolScheduler{
		policies: registered, sandbox: sandbox, approvals: approvals,
		semaphore: make(chan struct{}, maximumConcurrency),
		receipts: make(map[string]AgentToolReceipt),
		flights: make(map[string]*agentToolFlight),
	}, nil
}

func decodeToolSchemaObject(raw json.RawMessage) (map[string]json.RawMessage, error) {
	var object map[string]json.RawMessage
	if err := json.Unmarshal(raw, &object); err != nil || object == nil {
		return nil, errors.New("schema must be a JSON object")
	}
	return object, nil
}

func validateToolSchemaDefinition(schema map[string]json.RawMessage, depth int) error {
	if depth > 8 {
		return errors.New("schema nesting exceeds eight levels")
	}
	var schemaType string
	if err := json.Unmarshal(schema["type"], &schemaType); err != nil {
		return errors.New("schema must declare a type")
	}
	switch schemaType {
	case "object":
		properties := map[string]json.RawMessage{}
		if len(schema["properties"]) > 0 {
			if err := json.Unmarshal(schema["properties"], &properties); err != nil {
				return errors.New("object properties must be a JSON object")
			}
		}
		for name, raw := range properties {
			if name == "" || len(name) > 128 {
				return errors.New("object property name is invalid")
			}
			child, err := decodeToolSchemaObject(raw)
			if err != nil {
				return err
			}
			if err := validateToolSchemaDefinition(child, depth+1); err != nil {
				return err
			}
		}
		var required []string
		if len(schema["required"]) > 0 {
			if err := json.Unmarshal(schema["required"], &required); err != nil {
				return errors.New("required must be an array of property names")
			}
		}
		for _, name := range required {
			if _, ok := properties[name]; !ok {
				return fmt.Errorf("required property %q is not declared", name)
			}
		}
		if raw, ok := schema["additionalProperties"]; ok {
			var allowed bool
			if err := json.Unmarshal(raw, &allowed); err != nil || allowed {
				return errors.New("additionalProperties must be false")
			}
		}
	case "array":
		if len(schema["items"]) == 0 {
			return errors.New("array schema must declare items")
		}
		child, err := decodeToolSchemaObject(schema["items"])
		if err != nil {
			return err
		}
		if err := validateToolSchemaDefinition(child, depth+1); err != nil {
			return err
		}
	case "string", "integer", "number", "boolean":
		// Scalar schema. Bounds and enums are checked for each actual proposal.
	default:
		return fmt.Errorf("unsupported schema type %q", schemaType)
	}
	if _, exists := schema["$ref"]; exists {
		return errors.New("external or recursive schema references are not supported")
	}
	return nil
}

func validateToolValue(value any, schema map[string]json.RawMessage, depth int) error {
	if depth > 8 {
		return errors.New("tool arguments exceed the schema nesting limit")
	}
	var schemaType string
	if err := json.Unmarshal(schema["type"], &schemaType); err != nil {
		return errors.New("tool argument schema type is missing")
	}
	switch schemaType {
	case "object":
		object, ok := value.(map[string]any)
		if !ok {
			return errors.New("tool arguments must be an object")
		}
		properties := map[string]json.RawMessage{}
		if raw := schema["properties"]; len(raw) > 0 {
			if err := json.Unmarshal(raw, &properties); err != nil {
				return errors.New("tool property schema is invalid")
			}
		}
		required := []string{}
		if raw := schema["required"]; len(raw) > 0 {
			if err := json.Unmarshal(raw, &required); err != nil {
				return errors.New("tool required-property schema is invalid")
			}
		}
		for _, name := range required {
			if _, ok := object[name]; !ok {
				return fmt.Errorf("required tool argument %q is missing", name)
			}
		}
		for name, item := range object {
			raw, ok := properties[name]
			if !ok {
				return fmt.Errorf("unexpected tool argument %q", name)
			}
			child, err := decodeToolSchemaObject(raw)
			if err != nil {
				return err
			}
			if err := validateToolValue(item, child, depth+1); err != nil {
				return fmt.Errorf("tool argument %q: %w", name, err)
			}
		}
	case "array":
		array, ok := value.([]any)
		if !ok {
			return errors.New("value must be an array")
		}
		var maximum int
		if raw := schema["maxItems"]; len(raw) > 0 {
			_ = json.Unmarshal(raw, &maximum)
		}
		if maximum > 0 && len(array) > maximum {
			return errors.New("array exceeds maxItems")
		}
		child, err := decodeToolSchemaObject(schema["items"])
		if err != nil {
			return err
		}
		for index, item := range array {
			if err := validateToolValue(item, child, depth+1); err != nil {
				return fmt.Errorf("array item %d: %w", index, err)
			}
		}
	case "string":
		text, ok := value.(string)
		if !ok {
			return errors.New("value must be a string")
		}
		var minimum, maximum int
		if raw := schema["minLength"]; len(raw) > 0 {
			_ = json.Unmarshal(raw, &minimum)
		}
		if raw := schema["maxLength"]; len(raw) > 0 {
			_ = json.Unmarshal(raw, &maximum)
		}
		if len(text) < minimum || (maximum > 0 && len(text) > maximum) {
			return errors.New("string length is outside the schema limits")
		}
	case "integer":
		number, ok := value.(float64)
		if !ok || math.Trunc(number) != number {
			return errors.New("value must be an integer")
		}
		if err := validateToolNumericBounds(number, schema); err != nil {
			return err
		}
	case "number":
		number, ok := value.(float64)
		if !ok || math.IsNaN(number) || math.IsInf(number, 0) {
			return errors.New("value must be a finite number")
		}
		if err := validateToolNumericBounds(number, schema); err != nil {
			return err
		}
	case "boolean":
		if _, ok := value.(bool); !ok {
			return errors.New("value must be a boolean")
		}
	}
	if raw := schema["enum"]; len(raw) > 0 {
		var options []any
		if err := json.Unmarshal(raw, &options); err != nil {
			return errors.New("schema enum is invalid")
		}
		match := false
		for _, option := range options {
			left, _ := json.Marshal(option)
			right, _ := json.Marshal(value)
			if string(left) == string(right) {
				match = true
				break
			}
		}
		if !match {
			return errors.New("value is outside the schema enum")
		}
	}
	return nil
}

func validateToolNumericBounds(value float64, schema map[string]json.RawMessage) error {
	var minimum, maximum *float64
	if raw := schema["minimum"]; len(raw) > 0 {
		var parsed float64
		if err := json.Unmarshal(raw, &parsed); err != nil {
			return errors.New("minimum is invalid")
		}
		minimum = &parsed
	}
	if raw := schema["maximum"]; len(raw) > 0 {
		var parsed float64
		if err := json.Unmarshal(raw, &parsed); err != nil {
			return errors.New("maximum is invalid")
		}
		maximum = &parsed
	}
	if (minimum != nil && value < *minimum) || (maximum != nil && value > *maximum) {
		return errors.New("number is outside the schema bounds")
	}
	return nil
}

func validateAgentToolProposal(proposal AgentToolProposal, policy AgentToolPolicy) error {
	if proposal.RequestID == "" || len(proposal.RequestID) > 96 ||
		proposal.CallID == "" || len(proposal.CallID) > 128 ||
		proposal.Name != policy.Name || proposal.Capability != policy.Capability {
		return errors.New("tool proposal identity or capability does not match the registered policy")
	}
	if !agentIdempotencyPattern.MatchString(proposal.IdempotencyKey) {
		return errors.New("tool idempotency key is missing or invalid")
	}
	if len(proposal.Arguments) == 0 || len(proposal.Arguments) > 1<<20 || !json.Valid(proposal.Arguments) {
		return errors.New("tool arguments are missing, malformed or oversized")
	}
	var value any
	decoder := json.NewDecoder(strings.NewReader(string(proposal.Arguments)))
	decoder.UseNumber()
	if err := decoder.Decode(&value); err != nil {
		return fmt.Errorf("decode tool arguments: %w", err)
	}
	value, err := normalizeToolJSONNumbers(value)
	if err != nil {
		return err
	}
	schema, err := decodeToolSchemaObject(policy.ParameterSchema)
	if err != nil {
		return err
	}
	return validateToolValue(value, schema, 0)
}

func normalizeToolJSONNumbers(value any) (any, error) {
	switch item := value.(type) {
	case json.Number:
		number, err := item.Float64()
		if err != nil || math.IsInf(number, 0) || math.IsNaN(number) {
			return nil, errors.New("tool argument contains an invalid number")
		}
		return number, nil
	case []any:
		result := make([]any, len(item))
		for index, child := range item {
			normalized, err := normalizeToolJSONNumbers(child)
			if err != nil {
				return nil, err
			}
			result[index] = normalized
		}
		return result, nil
	case map[string]any:
		result := make(map[string]any, len(item))
		for key, child := range item {
			normalized, err := normalizeToolJSONNumbers(child)
			if err != nil {
				return nil, err
			}
			result[key] = normalized
		}
		return result, nil
	default:
		return value, nil
	}
}

func cloneAgentToolReceipt(receipt AgentToolReceipt) AgentToolReceipt {
	receipt.Output = append([]byte(nil), receipt.Output...)
	return receipt
}

func (scheduler *AgentToolScheduler) Execute(ctx context.Context, proposal AgentToolProposal) (AgentToolReceipt, error) {
	if scheduler == nil || ctx == nil {
		return AgentToolReceipt{}, errors.New("tool scheduler and context are required")
	}
	policy, ok := scheduler.policies[proposal.Name]
	if !ok {
		return AgentToolReceipt{}, errors.New("tool is not registered")
	}
	if err := validateAgentToolProposal(proposal, policy); err != nil {
		return AgentToolReceipt{}, err
	}
	if policy.RequiresApproval {
		if proposal.ApprovalRef == "" || scheduler.approvals == nil {
			return AgentToolReceipt{}, errors.New("tool requires an approval receipt")
		}
		if err := scheduler.approvals.VerifyToolApproval(ctx, proposal.RequestID, proposal.Name, proposal.ApprovalRef); err != nil {
			return AgentToolReceipt{}, fmt.Errorf("tool approval verification failed: %w", err)
		}
	}
	argumentsDigest := sha256.Sum256(proposal.Arguments)
	fingerprint := hex.EncodeToString(argumentsDigest[:]) + ":" + proposal.Name + ":" + proposal.Capability + ":" + proposal.ApprovalRef + ":" + proposal.CallID
	cacheKey := proposal.RequestID + ":" + proposal.IdempotencyKey

	scheduler.mu.Lock()
	if flight, exists := scheduler.flights[cacheKey]; exists {
		if flight.fingerprint != fingerprint {
			scheduler.mu.Unlock()
			return AgentToolReceipt{}, errors.New("in-flight idempotency key was reused with different tool arguments")
		}
		scheduler.mu.Unlock()
		select {
		case <-ctx.Done():
			return AgentToolReceipt{}, ctx.Err()
		case <-flight.done:
			receipt := cloneAgentToolReceipt(flight.receipt)
			if flight.err != nil {
				return receipt, flight.err
			}
			return receipt, nil
		}
	}
	if receipt, exists := scheduler.receipts[cacheKey]; exists {
		scheduler.mu.Unlock()
		receipt = cloneAgentToolReceipt(receipt)
		if receipt.InputFingerprint != fingerprint {
			return receipt, errors.New("idempotency key was already consumed by a different tool request")
		}
		if receipt.Status != "completed" {
			return receipt, fmt.Errorf("tool execution is already finalized with status %s", receipt.Status)
		}
		return receipt, nil
	}
	if len(scheduler.receipts) >= maxAgentToolReceipts {
		scheduler.mu.Unlock()
		return AgentToolReceipt{}, errors.New("agent tool receipt capacity reached")
	}
	flight := &agentToolFlight{fingerprint: fingerprint, done: make(chan struct{})}
	scheduler.flights[cacheKey] = flight
	scheduler.mu.Unlock()

	started := time.Now().UTC()
	finish := func(receipt AgentToolReceipt, err error) (AgentToolReceipt, error) {
		scheduler.mu.Lock()
		flight.receipt = cloneAgentToolReceipt(receipt)
		flight.err = err
		scheduler.receipts[cacheKey] = cloneAgentToolReceipt(receipt)
		delete(scheduler.flights, cacheKey)
		close(flight.done)
		scheduler.mu.Unlock()
		return cloneAgentToolReceipt(receipt), err
	}

	callCtx, cancel := context.WithTimeout(ctx, policy.MaximumDuration)
	defer cancel()
	select {
	case scheduler.semaphore <- struct{}{}:
		defer func() { <-scheduler.semaphore }()
	case <-callCtx.Done():
		return finish(AgentToolReceipt{
			RequestID: proposal.RequestID, CallID: proposal.CallID, IdempotencyKey: proposal.IdempotencyKey,
			ToolName: policy.Name, InputFingerprint: fingerprint, Status: "cancelled",
			StartedAt: started, CompletedAt: time.Now().UTC(), ErrorCode: "deadline-exceeded",
		}, callCtx.Err())
	}
	request := AgentSandboxRequest{
		RequestID: proposal.RequestID, ToolCallID: proposal.CallID,
		IdempotencyKey: proposal.IdempotencyKey, ToolName: policy.Name,
		Capability: policy.Capability, Arguments: append(json.RawMessage(nil), proposal.Arguments...),
		FilesystemScopes: append([]string(nil), policy.FilesystemScopes...),
		NetworkAllowed: policy.NetworkAllowed,
		MaximumOutputBytes: policy.MaximumOutputBytes,
		MaximumMemoryBytes: policy.MaximumMemoryBytes,
	}
	output, err := scheduler.sandbox.ExecuteIsolated(callCtx, request)
	completed := time.Now().UTC()
	receipt := AgentToolReceipt{
		RequestID: proposal.RequestID, CallID: proposal.CallID, IdempotencyKey: proposal.IdempotencyKey,
		ToolName: policy.Name, InputFingerprint: fingerprint, StartedAt: started, CompletedAt: completed,
	}
	if err != nil {
		receipt.Status = "failed"
		receipt.ErrorCode = "sandbox-execution-failed"
		return finish(receipt, fmt.Errorf("isolated tool execution failed: %w", err))
	}
	if int64(len(output)) > policy.MaximumOutputBytes {
		receipt.Status = "rejected"
		receipt.ErrorCode = "sandbox-output-limit"
		return finish(receipt, errors.New("sandbox output exceeded the registered limit"))
	}
	digest := sha256.Sum256(output)
	receipt.Status = "completed"
	receipt.OutputSHA256 = hex.EncodeToString(digest[:])
	receipt.OutputBytes = int64(len(output))
	receipt.Output = append([]byte(nil), output...)
	return finish(receipt, nil)
}

func (scheduler *AgentToolScheduler) Receipt(requestID, idempotencyKey string) (AgentToolReceipt, bool) {
	if scheduler == nil {
		return AgentToolReceipt{}, false
	}
	scheduler.mu.Lock()
	defer scheduler.mu.Unlock()
	receipt, ok := scheduler.receipts[requestID+":"+idempotencyKey]
	return cloneAgentToolReceipt(receipt), ok
}


// Policy returns a defensive copy of a host-registered tool policy.
func (scheduler *AgentToolScheduler) Policy(name string) (AgentToolPolicy, bool) {
	if scheduler == nil {
		return AgentToolPolicy{}, false
	}
	policy, ok := scheduler.policies[name]
	if !ok {
		return AgentToolPolicy{}, false
	}
	policy.ParameterSchema = append(json.RawMessage(nil), policy.ParameterSchema...)
	policy.FilesystemScopes = append([]string(nil), policy.FilesystemScopes...)
	return policy, true
}
