package main

import (
	"context"
	"crypto/sha256"
	"encoding/hex"
	"errors"
	"fmt"
)

type AgentPlanningRuntime interface {
	Complete(context.Context, NeuroCompletionRequest) (NeuroCompletionResult, error)
}

type AgentToolApprovalResolver interface {
	ResolveToolApproval(context.Context, string, string, string) (string, error)
}

type AgentToolExecutionResult struct {
	CallID string
	ToolName string
	Receipt AgentToolReceipt
	Status string
	Error string
	UntrustedOutput bool
}

type AgentTurnResult struct {
	RequestID string
	Text string
	ProviderID string
	ModelID string
	ToolResults []AgentToolExecutionResult
	AwaitingModelContinuation bool
}

// AgentTurnOrchestrator connects model proposals to the capability-gated
// scheduler. Model output never directly selects capabilities or approval refs.
type AgentTurnOrchestrator struct {
	Runtime AgentPlanningRuntime
	Scheduler *AgentToolScheduler
	Approvals AgentToolApprovalResolver
}

func (orchestrator *AgentTurnOrchestrator) Run(ctx context.Context,
	request NeuroCompletionRequest) (AgentTurnResult, error) {
	if orchestrator == nil || orchestrator.Runtime == nil || orchestrator.Scheduler == nil || ctx == nil {
		return AgentTurnResult{}, errors.New("agent turn orchestrator, runtime, scheduler and context are required")
	}
	completion, err := orchestrator.Runtime.Complete(ctx, request)
	if err != nil {
		return AgentTurnResult{}, fmt.Errorf("agent planning request failed: %w", err)
	}
	if completion.RequestID == "" || len(completion.RequestID) > 96 || completion.RequestID != request.Route.ID {
		return AgentTurnResult{}, errors.New("planner returned a missing, oversized or mismatched request ID")
	}
	result := AgentTurnResult{
		RequestID: completion.RequestID, Text: completion.Text,
		ProviderID: completion.ProviderID, ModelID: completion.ModelID,
		ToolResults: make([]AgentToolExecutionResult, 0, len(completion.ToolCalls)),
	}
	if len(completion.ToolCalls) == 0 {
		return result, nil
	}
	if len(completion.ToolCalls) > maxAgentToolCalls {
		return result, errors.New("model proposed more tool calls than the configured turn limit")
	}
	requested := make(map[string]struct{}, len(request.Route.RequestedTools))
	for _, name := range request.Route.RequestedTools {
		requested[name] = struct{}{}
	}
	seenCalls := make(map[string]struct{}, len(completion.ToolCalls))
	for _, call := range completion.ToolCalls {
		if _, duplicate := seenCalls[call.ID]; duplicate || call.ID == "" {
			return result, errors.New("model returned a duplicate or empty tool-call ID")
		}
		seenCalls[call.ID] = struct{}{}
		if _, explicitlyRequested := requested[call.Name]; !explicitlyRequested {
			return result, fmt.Errorf("model proposed tool %q outside the request capability grant", call.Name)
		}
		policy, registered := orchestrator.Scheduler.Policy(call.Name)
		if !registered {
			return result, fmt.Errorf("model proposed unregistered tool %q", call.Name)
		}
		approvalRef := ""
		if policy.RequiresApproval {
			if orchestrator.Approvals == nil {
				return result, fmt.Errorf("tool %q requires a host approval resolver", call.Name)
			}
			approvalRef, err = orchestrator.Approvals.ResolveToolApproval(
				ctx, completion.RequestID, call.Name, call.ID)
			if err != nil {
				return result, fmt.Errorf("resolve approval for tool %q: %w", call.Name, err)
			}
		}
		idempotencyDigest := sha256.Sum256([]byte(completion.RequestID + "\x00" + call.ID))
		proposal := AgentToolProposal{
			RequestID: completion.RequestID,
			CallID: call.ID,
			Name: call.Name,
			Arguments: append([]byte(nil), call.Arguments...),
			Capability: policy.Capability,
			ApprovalRef: approvalRef,
			IdempotencyKey: "agent-" + hex.EncodeToString(idempotencyDigest[:]),
		}
		receipt, executionErr := orchestrator.Scheduler.Execute(ctx, proposal)
		item := AgentToolExecutionResult{
			CallID: call.ID, ToolName: call.Name, Receipt: receipt,
			Status: receipt.Status, UntrustedOutput: len(receipt.Output) > 0,
		}
		if executionErr != nil {
			item.Error = executionErr.Error()
			result.ToolResults = append(result.ToolResults, item)
			return result, fmt.Errorf("tool %s did not complete: %w", call.Name, executionErr)
		}
		result.ToolResults = append(result.ToolResults, item)
	}
	result.AwaitingModelContinuation = true
	return result, nil
}
