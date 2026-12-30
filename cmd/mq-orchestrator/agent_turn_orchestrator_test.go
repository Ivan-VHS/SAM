package main

import (
	"context"
	"encoding/json"
	"errors"
	"testing"
	"time"
)

type fixturePlanningRuntime struct {
	result NeuroCompletionResult
	err error
}
func (runtime fixturePlanningRuntime) Complete(context.Context, NeuroCompletionRequest) (NeuroCompletionResult, error) {
	return runtime.result, runtime.err
}

type fixtureToolApprovalResolver struct { reference string; err error }
func (resolver fixtureToolApprovalResolver) ResolveToolApproval(context.Context, string, string, string) (string, error) {
	return resolver.reference, resolver.err
}

func TestAgentTurnOrchestratorExecutesOnlyGrantedRegisteredTools(t *testing.T) {
	sandbox := &fixtureAgentSandbox{output: []byte("tool result is untrusted")}
	schema := json.RawMessage(`{"type":"object","properties":{"path":{"type":"string"}},"required":["path"],"additionalProperties":false}`)
	scheduler, err := NewAgentToolScheduler([]AgentToolPolicy{{
		Name: "read_project", Capability: "filesystem.read",
		ParameterSchema: schema, MaximumDuration: time.Second,
		MaximumOutputBytes: 1024, MaximumMemoryBytes: 1 << 20,
	}}, sandbox, nil, 1)
	if err != nil {
		t.Fatal(err)
	}
	planner := fixturePlanningRuntime{result: NeuroCompletionResult{
		RequestID: "agent-request", ProviderID: "local", ModelID: "fixture",
		Text: "I will inspect the approved project file.",
		ToolCalls: []NeuroToolProposal{{
			ID: "call-1", Name: "read_project",
			Arguments: json.RawMessage(`{"path":"README.md"}`),
		}},
	}}
	orchestrator := &AgentTurnOrchestrator{Runtime: planner, Scheduler: scheduler}
	request := NeuroCompletionRequest{
		Route: NeuroRequest{ID: "agent-request", RequestedTools: []string{"read_project"}},
		Tools: []NeuroToolDefinition{{Name: "read_project", Parameters: schema}},
	}
	result, err := orchestrator.Run(context.Background(), request)
	if err != nil {
		t.Fatal(err)
	}
	if result.Text == "" || len(result.ToolResults) != 1 ||
		result.ToolResults[0].Status != "completed" ||
		!result.ToolResults[0].UntrustedOutput ||
		!result.AwaitingModelContinuation || sandbox.calls != 1 {
		t.Fatalf("tool call was not safely orchestrated: %+v", result)
	}
}

func TestAgentTurnOrchestratorRejectsUngrantableModelToolCalls(t *testing.T) {
	sandbox := &fixtureAgentSandbox{output: []byte("should not run")}
	schema := json.RawMessage(`{"type":"object","properties":{},"additionalProperties":false}`)
	scheduler, err := NewAgentToolScheduler([]AgentToolPolicy{{
		Name: "read_project", Capability: "filesystem.read", ParameterSchema: schema,
		MaximumDuration: time.Second, MaximumOutputBytes: 1024, MaximumMemoryBytes: 1 << 20,
	}}, sandbox, nil, 1)
	if err != nil {
		t.Fatal(err)
	}
	planner := fixturePlanningRuntime{result: NeuroCompletionResult{
		RequestID: "agent-request",
		ToolCalls: []NeuroToolProposal{{ID: "call-1", Name: "write_project", Arguments: json.RawMessage(`{}`)}},
	}}
	orchestrator := &AgentTurnOrchestrator{Runtime: planner, Scheduler: scheduler}
	request := NeuroCompletionRequest{
		Route: NeuroRequest{ID: "agent-request", RequestedTools: []string{"read_project"}},
		Tools: []NeuroToolDefinition{{Name: "read_project", Parameters: schema}},
	}
	if _, err := orchestrator.Run(context.Background(), request); err == nil {
		t.Fatal("model-selected tool outside the granted list was executed")
	}
	if sandbox.calls != 0 {
		t.Fatal("ungranted model tool call reached the sandbox")
	}
}

func TestAgentTurnOrchestratorRequiresHostApprovalForSideEffects(t *testing.T) {
	sandbox := &fixtureAgentSandbox{output: []byte("done")}
	approval := &fixtureApprovalVerifier{}
	schema := json.RawMessage(`{"type":"object","properties":{"path":{"type":"string"}},"required":["path"],"additionalProperties":false}`)
	scheduler, err := NewAgentToolScheduler([]AgentToolPolicy{{
		Name: "write_project", Capability: "filesystem.write",
		ParameterSchema: schema, RequiresApproval: true,
		MaximumDuration: time.Second, MaximumOutputBytes: 1024, MaximumMemoryBytes: 1 << 20,
	}}, sandbox, approval, 1)
	if err != nil {
		t.Fatal(err)
	}
	planner := fixturePlanningRuntime{result: NeuroCompletionResult{
		RequestID: "agent-request", ToolCalls: []NeuroToolProposal{{
			ID: "call-1", Name: "write_project", Arguments: json.RawMessage(`{"path":"README.md"}`),
		}},
	}}
	orchestrator := &AgentTurnOrchestrator{Runtime: planner, Scheduler: scheduler}
	request := NeuroCompletionRequest{
		Route: NeuroRequest{ID: "agent-request", RequestedTools: []string{"write_project"}},
		Tools: []NeuroToolDefinition{{Name: "write_project", Parameters: schema}},
	}
	if _, err := orchestrator.Run(context.Background(), request); err == nil {
		t.Fatal("write tool executed without a human approval resolver")
	}
	orchestrator.Approvals = fixtureToolApprovalResolver{reference: "approval:approved"}
	result, err := orchestrator.Run(context.Background(), request)
	if err != nil {
		t.Fatal(err)
	}
	if len(result.ToolResults) != 1 || approval.calls != 1 || sandbox.calls != 1 {
		t.Fatalf("approved write did not pass through the approval and sandbox gates: %+v", result)
	}
}

func TestAgentTurnOrchestratorSurfacesPlannerErrors(t *testing.T) {
	planner := fixturePlanningRuntime{err: errors.New("provider unavailable")}
	orchestrator := &AgentTurnOrchestrator{Runtime: planner, Scheduler: &AgentToolScheduler{}}
	if _, err := orchestrator.Run(context.Background(), NeuroCompletionRequest{}); err == nil {
		t.Fatal("planner error was not returned")
	}
}
