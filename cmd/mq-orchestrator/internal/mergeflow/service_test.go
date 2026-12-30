package mergeflow

import (
	"context"
	"errors"
	"reflect"
	"testing"

	"github.com/Ivan-VHS/SAM/cmd/mq-orchestrator/internal/mergegate"
)

type actuatorStub struct {
	calls int
	err   error
	node  string
	sha   string
	key   string
	method MergeMethod
}

func (stub *actuatorStub) RequestAutoMerge(
	_ context.Context,
	idempotencyKey string,
	nodeID string,
	method MergeMethod,
	expectedHeadSHA string,
) error {
	stub.calls++
	stub.key = idempotencyKey
	stub.node = nodeID
	stub.method = method
	stub.sha = expectedHeadSHA
	return stub.err
}

func eligibleCandidate() Candidate {
	return Candidate{
		Snapshot: mergegate.PullRequest{
			Repo: "Ivan-VHS/SAM", ID: "PR-node", Title: "feat(queue): request auto merge",
			Open: true, CIGreen: true, ChecksPresent: true,
			Approvals: 1, RequiredApprovals: 1, ThreadsResolved: true,
			AutoMergeIntent: true,
		},
		Repository: "Ivan-VHS/SAM",
		PullRequestNumber: 42,
		NodeID: "PR_node_id",
		HeadSHA: "0123456789abcdef0123456789abcdef01234567",
		MergeMethod: MergeMethodSquash,
	}
}

func TestAdmitUsesCanonicalGateBeforeQueueing(t *testing.T) {
	queue, _ := NewQueue(4)
	service := &Service{Queue: queue}
	candidate := eligibleCandidate()
	candidate.Snapshot.CIGreen = false

	record, decision, err := service.Admit("key-denied", candidate)
	if err != nil {
		t.Fatalf("denied gate should be a normal decision: %v", err)
	}
	if decision.Allowed || record.IdempotencyKey != "" {
		t.Fatalf("denied candidate entered the queue: %+v %+v", record, decision)
	}
	if _, ok := queue.NextQueued(); ok {
		t.Fatal("queue must remain empty after a denied decision")
	}
}

func TestQueueEnqueueIsIdempotentAndBounded(t *testing.T) {
	queue, _ := NewQueue(1)
	candidate := eligibleCandidate()

	first, err := queue.Enqueue("key-1", candidate)
	if err != nil {
		t.Fatal(err)
	}
	second, err := queue.Enqueue("key-1", candidate)
	if err != nil {
		t.Fatal(err)
	}
	if !reflect.DeepEqual(first, second) {
		t.Fatalf("idempotent retry changed the queue record: %+v != %+v", first, second)
	}

	other := eligibleCandidate()
	other.PullRequestNumber = 43
	if _, err := queue.Enqueue("key-1", other); !errors.Is(err, ErrIdempotencyConflict) {
		t.Fatalf("expected idempotency conflict, got %v", err)
	}
	if _, err := queue.Enqueue("key-2", other); !errors.Is(err, ErrQueueFull) {
		t.Fatalf("expected bounded queue rejection, got %v", err)
	}
}

func TestDispatchRequestsAutoMergeWithoutClaimingMergeCompletion(t *testing.T) {
	queue, _ := NewQueue(4)
	actuator := &actuatorStub{}
	service := &Service{Queue: queue, Actuator: actuator}
	candidate := eligibleCandidate()

	_, decision, err := service.Admit("key-1", candidate)
	if err != nil || !decision.Allowed {
		t.Fatalf("eligible candidate rejected: %+v %v", decision, err)
	}
	record, dispatched, err := service.DispatchNext(context.Background())
	if err != nil || !dispatched {
		t.Fatalf("expected one Auto-Merge request: %+v %v", record, err)
	}
	if actuator.calls != 1 || actuator.key != "key-1" || actuator.node != candidate.NodeID ||
		actuator.method != MergeMethodSquash || actuator.sha != candidate.HeadSHA {
		t.Fatalf("unexpected actuator call: %+v", actuator)
	}
	if record.Phase != PhaseRequested {
		t.Fatalf("request phase not recorded: %+v", record)
	}
	if record.Phase == Phase("merged") {
		t.Fatal("an Auto-Merge request must not be reported as a completed merge")
	}
	if _, dispatched, err := service.DispatchNext(context.Background()); err != nil || dispatched {
		t.Fatalf("requested record must not be dispatched twice: %v %v", dispatched, err)
	}
}

func TestActuatorFailureLeavesCandidateQueuedForRetry(t *testing.T) {
	queue, _ := NewQueue(4)
	actuator := &actuatorStub{err: errors.New("host unavailable")}
	service := &Service{Queue: queue, Actuator: actuator}
	_, decision, err := service.Admit("key-retry", eligibleCandidate())
	if err != nil || !decision.Allowed {
		t.Fatalf("eligible candidate rejected: %+v %v", decision, err)
	}

	record, dispatched, err := service.DispatchNext(context.Background())
	if err == nil || dispatched {
		t.Fatalf("expected failed host request, got dispatched=%v err=%v", dispatched, err)
	}
	if record.Phase != PhaseQueued {
		t.Fatalf("failed host call must leave queue item retryable: %+v", record)
	}
}

func TestCandidateRequiresStableHostIdentityAndHeadSHA(t *testing.T) {
	queue, _ := NewQueue(4)
	candidate := eligibleCandidate()
	candidate.HeadSHA = "not-a-sha"
	if _, err := queue.Enqueue("key-invalid", candidate); !errors.Is(err, ErrInvalidCandidate) {
		t.Fatalf("expected invalid candidate rejection, got %v", err)
	}
}

