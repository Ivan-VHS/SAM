package main

import (
	"errors"
	"strings"
	"testing"
	"time"
)

func agentSpec(id, key string, dependencies ...string) AgentTaskSpec {
	return AgentTaskSpec{
		ID: id, IdempotencyKey: key, Kind: "analysis.context_pack",
		RequiredCapabilities: []string{"memory.read", "model.local"},
		Dependencies: dependencies,
		InputSHA256: strings.Repeat("a", 64),
		MaxSteps: 1200, MaxMemoryBytes: 8 << 20, MaxAttempts: 2,
		Deadline: time.Date(2026, 12, 24, 18, 0, 0, 0, time.UTC),
	}
}

func testAgentTime() time.Time {
	return time.Date(2026, 12, 24, 16, 0, 0, 0, time.UTC)
}

func TestAgentTaskSubmitIsIdempotentAndRejectsKeyReuse(t *testing.T) {
	ledger := NewAgentTaskLedger(8)
	spec := agentSpec("task-1", "idem-1")
	first, err := ledger.Submit(spec, testAgentTime())
	if err != nil {
		t.Fatal(err)
	}
	second, err := ledger.Submit(spec, testAgentTime().Add(time.Minute))
	if err != nil {
		t.Fatal(err)
	}
	if first.ID != second.ID || first.Sequence != second.Sequence {
		t.Fatalf("same idempotency key must return the original task: first=%+v second=%+v", first, second)
	}

	conflict := spec
	conflict.MaxSteps++
	if _, err := ledger.Submit(conflict, testAgentTime()); !errors.Is(err, ErrAgentIdempotencyConflict) {
		t.Fatalf("reusing a key with a different payload must conflict, got %v", err)
	}
}

func TestAgentTaskDependenciesAndCapabilitiesAreFailClosed(t *testing.T) {
	ledger := NewAgentTaskLedger(8)
	parent, err := ledger.Submit(agentSpec("parent", "parent-key"), testAgentTime())
	if err != nil {
		t.Fatal(err)
	}
	child, err := ledger.Submit(agentSpec("child", "child-key", parent.ID), testAgentTime())
	if err != nil {
		t.Fatal(err)
	}
	if _, err := ledger.ClaimReady("worker-a", []string{"memory.read"}, testAgentTime(), time.Minute); !errors.Is(err, ErrAgentNoReadyTask) {
		t.Fatalf("worker lacking capabilities must not claim work, got %v", err)
	}
	if _, err := ledger.ClaimReady("worker-a", []string{"memory.read", "model.local"}, testAgentTime(), time.Minute); !errors.Is(err, ErrAgentNoReadyTask) {
		t.Fatalf("dependent task must wait for its parent, got %v", err)
	}
	if snap, ok := ledger.Snapshot(child.ID); !ok || snap.State != AgentTaskQueued {
		t.Fatalf("dependent task should remain queued: %+v, %v", snap, ok)
	}
}

func TestAgentTaskLeaseCompletionAndAuditChain(t *testing.T) {
	ledger := NewAgentTaskLedger(8)
	task, err := ledger.Submit(agentSpec("task-1", "idem-1"), testAgentTime())
	if err != nil {
		t.Fatal(err)
	}
	lease, err := ledger.ClaimReady("worker-a", []string{"memory.read", "model.local"}, testAgentTime(), 5*time.Minute)
	if err != nil {
		t.Fatal(err)
	}
	if lease.TaskID != task.ID || lease.MaxSteps != 1200 || lease.MaxMemoryBytes != 8<<20 {
		t.Fatalf("lease did not retain task bounds: %+v", lease)
	}
	receipt, err := ledger.Complete(lease, strings.Repeat("b", 64), 900, 4<<20, testAgentTime().Add(time.Minute))
	if err != nil {
		t.Fatal(err)
	}
	if receipt.State != AgentTaskSucceeded || receipt.Sequence == 0 || receipt.EventSHA256 == "" {
		t.Fatalf("completion receipt is incomplete: %+v", receipt)
	}
	if snap, ok := ledger.Snapshot(task.ID); !ok || snap.State != AgentTaskSucceeded {
		t.Fatalf("task should be completed: %+v, %v", snap, ok)
	}
}

func TestAgentTaskBudgetAndExpiredLeaseAreRejected(t *testing.T) {
	t.Run("step budget", func(t *testing.T) {
		ledger := NewAgentTaskLedger(4)
		_, err := ledger.Submit(agentSpec("task-1", "idem-1"), testAgentTime())
		if err != nil {
			t.Fatal(err)
		}
		lease, err := ledger.ClaimReady("worker-a", []string{"memory.read", "model.local"}, testAgentTime(), time.Minute)
		if err != nil {
			t.Fatal(err)
		}
		if _, err := ledger.Complete(lease, strings.Repeat("b", 64), 1201, 1, testAgentTime().Add(time.Second)); !errors.Is(err, ErrAgentBudgetExceeded) {
			t.Fatalf("steps above the declared budget must fail, got %v", err)
		}
	})

	t.Run("expired lease", func(t *testing.T) {
		ledger := NewAgentTaskLedger(4)
		_, err := ledger.Submit(agentSpec("task-1", "idem-1"), testAgentTime())
		if err != nil {
			t.Fatal(err)
		}
		lease, err := ledger.ClaimReady("worker-a", []string{"memory.read", "model.local"}, testAgentTime(), time.Minute)
		if err != nil {
			t.Fatal(err)
		}
		if _, err := ledger.Complete(lease, strings.Repeat("b", 64), 1, 1, testAgentTime().Add(2*time.Minute)); !errors.Is(err, ErrAgentLeaseExpired) {
			t.Fatalf("expired worker leases must not be accepted, got %v", err)
		}
	})
}

func TestAgentTaskRejectsWildcardCapabilitiesAndUnknownDependencies(t *testing.T) {
	ledger := NewAgentTaskLedger(4)
	spec := agentSpec("task-1", "idem-1")
	spec.RequiredCapabilities = []string{"*"}
	if _, err := ledger.Submit(spec, testAgentTime()); !errors.Is(err, ErrAgentInvalidSpec) {
		t.Fatalf("wildcard capabilities must be rejected, got %v", err)
	}
	unknown := agentSpec("task-2", "idem-2", "missing-task")
	if _, err := ledger.Submit(unknown, testAgentTime()); !errors.Is(err, ErrAgentUnknownDependency) {
		t.Fatalf("unknown dependencies must be rejected, got %v", err)
	}
}
