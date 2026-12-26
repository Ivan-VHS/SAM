package main

import (
	"context"
	"errors"
	"encoding/json"
	"strings"
	"sync"
	"testing"
	"time"
)

type fixtureApprovalVerifier struct {
	err error
	calls int
}
func (verifier *fixtureApprovalVerifier) VerifyToolApproval(_ context.Context, requestID, toolName, approvalRef string) error {
	verifier.calls++
	if requestID == "" || toolName == "" || approvalRef != "approval:approved" {
		return errors.New("invalid approval receipt")
	}
	return verifier.err
}

type fixtureAgentSandbox struct {
	mu sync.Mutex
	calls int
	requests []AgentSandboxRequest
	output []byte
	err error
}
func (sandbox *fixtureAgentSandbox) ExecuteIsolated(_ context.Context, request AgentSandboxRequest) ([]byte, error) {
	sandbox.mu.Lock()
	defer sandbox.mu.Unlock()
	sandbox.calls++
	sandbox.requests = append(sandbox.requests, request)
	return append([]byte(nil), sandbox.output...), sandbox.err
}

func fixtureToolScheduler(t *testing.T, requiresApproval bool) (*AgentToolScheduler, *fixtureAgentSandbox, *fixtureApprovalVerifier) {
	t.Helper()
	sandbox := &fixtureAgentSandbox{output: []byte("isolated result")}
	approval := &fixtureApprovalVerifier{}
	schema := json.RawMessage(`{"type":"object","properties":{"path":{"type":"string","minLength":1,"maxLength":64},"limit":{"type":"integer","minimum":1,"maximum":20}},"required":["path"],"additionalProperties":false}`)
	scheduler, err := NewAgentToolScheduler([]AgentToolPolicy{{
		Name: "read_project", Capability: "filesystem.read", Description: "Read an approved project artifact",
		ParameterSchema: schema, RequiresApproval: requiresApproval,
		NetworkAllowed: false, FilesystemScopes: []string{"local://project/readonly"},
		MaximumDuration: time.Second, MaximumOutputBytes: 1024, MaximumMemoryBytes: 8 << 20,
	}}, sandbox, approval, 2)
	if err != nil {
		t.Fatal(err)
	}
	return scheduler, sandbox, approval
}

func validToolProposal() AgentToolProposal {
	return AgentToolProposal{
		RequestID: "request-1", CallID: "call-1", Name: "read_project",
		Arguments: json.RawMessage(`{"path":"README.md","limit":5}`),
		Capability: "filesystem.read", IdempotencyKey: "tool-op-001",
	}
}

func TestAgentToolSchedulerRequiresIsolatedSandbox(t *testing.T) {
	_, err := NewAgentToolScheduler([]AgentToolPolicy{{
		Name: "read_project", Capability: "filesystem.read",
		ParameterSchema: json.RawMessage(`{"type":"object"}`),
		MaximumDuration: time.Second, MaximumOutputBytes: 1024, MaximumMemoryBytes: 1 << 20,
	}}, nil, nil, 1)
	if err == nil {
		t.Fatal("tool scheduler must fail closed without a host sandbox")
	}
}

func TestAgentToolSchedulerValidatesCapabilityAndArguments(t *testing.T) {
	scheduler, sandbox, _ := fixtureToolScheduler(t, false)
	proposal := validToolProposal()
	proposal.Capability = "filesystem.write"
	if _, err := scheduler.Execute(context.Background(), proposal); err == nil {
		t.Fatal("capability mismatch was accepted")
	}
	proposal = validToolProposal()
	proposal.Name = "shell_exec"
	if _, err := scheduler.Execute(context.Background(), proposal); err == nil {
		t.Fatal("unregistered tool was accepted")
	}
	proposal = validToolProposal()
	proposal.Arguments = json.RawMessage(`{"path":"README.md","unexpected":true}`)
	if _, err := scheduler.Execute(context.Background(), proposal); err == nil {
		t.Fatal("argument outside the registered schema was accepted")
	}
	proposal = validToolProposal()
	proposal.Arguments = json.RawMessage(`{"path":"README.md","limit":99}`)
	if _, err := scheduler.Execute(context.Background(), proposal); err == nil {
		t.Fatal("argument outside the numeric schema bound was accepted")
	}
	if sandbox.calls != 0 {
		t.Fatal("invalid proposals reached the sandbox")
	}
}

func TestAgentToolSchedulerRequiresAndVerifiesHumanApproval(t *testing.T) {
	scheduler, sandbox, verifier := fixtureToolScheduler(t, true)
	proposal := validToolProposal()
	if _, err := scheduler.Execute(context.Background(), proposal); err == nil {
		t.Fatal("tool without approval receipt was accepted")
	}
	proposal.ApprovalRef = "approval:approved"
	receipt, err := scheduler.Execute(context.Background(), proposal)
	if err != nil {
		t.Fatal(err)
	}
	if receipt.Status != "completed" || verifier.calls != 1 || sandbox.calls != 1 {
		t.Fatalf("approval did not gate the isolated execution: receipt=%+v approvals=%d calls=%d",
			receipt, verifier.calls, sandbox.calls)
	}
}

func TestAgentToolSchedulerIsIdempotentAndDetectsReplayMismatch(t *testing.T) {
	scheduler, sandbox, _ := fixtureToolScheduler(t, false)
	proposal := validToolProposal()
	first, err := scheduler.Execute(context.Background(), proposal)
	if err != nil {
		t.Fatal(err)
	}
	second, err := scheduler.Execute(context.Background(), proposal)
	if err != nil {
		t.Fatal(err)
	}
	if first.OutputSHA256 != second.OutputSHA256 || sandbox.calls != 1 {
		t.Fatalf("repeated idempotent request executed more than once: first=%+v second=%+v calls=%d",
			first, second, sandbox.calls)
	}
	if string(first.Output) != "isolated result" {
		t.Fatalf("tool output was not returned to the host for validation: %q", first.Output)
	}
	proposal.Arguments = json.RawMessage(`{"path":"different.txt"}`)
	if _, err := scheduler.Execute(context.Background(), proposal); err == nil ||
		!strings.Contains(err.Error(), "different tool request") {
		t.Fatalf("idempotency-key replay with different arguments was not rejected: %v", err)
	}
}

func TestAgentToolSchedulerEnforcesOutputLimitAndDeadline(t *testing.T) {
	scheduler, sandbox, _ := fixtureToolScheduler(t, false)
	sandbox.output = make([]byte, 2048)
	receipt, err := scheduler.Execute(context.Background(), validToolProposal())
	if err == nil || receipt.Status != "rejected" || receipt.ErrorCode != "sandbox-output-limit" {
		t.Fatalf("oversized sandbox output was accepted: receipt=%+v err=%v", receipt, err)
	}

	slowSandbox := &blockingFixtureSandbox{started: make(chan struct{})}
	schema := json.RawMessage(`{"type":"object","properties":{"path":{"type":"string"}},"required":["path"],"additionalProperties":false}`)
	slowScheduler, err := NewAgentToolScheduler([]AgentToolPolicy{{
		Name: "read_project", Capability: "filesystem.read", ParameterSchema: schema,
		MaximumDuration: 30*time.Millisecond, MaximumOutputBytes: 1024, MaximumMemoryBytes: 1<<20,
	}}, slowSandbox, nil, 1)
	if err != nil {
		t.Fatal(err)
	}
	_, err = slowScheduler.Execute(context.Background(), validToolProposal())
	if err == nil {
		t.Fatal("sandbox call exceeded its deadline but was accepted")
	}
}

type blockingFixtureSandbox struct { started chan struct{} }
func (sandbox *blockingFixtureSandbox) ExecuteIsolated(ctx context.Context, _ AgentSandboxRequest) ([]byte, error) {
	close(sandbox.started)
	<-ctx.Done()
	return nil, ctx.Err()
}
