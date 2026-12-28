package main

import (
	"strings"
	"testing"
	"time"

	"github.com/Ivan-VHS/SAM/cmd/mq-orchestrator/internal/mergegate"
)

func TestUnifiedFacadeEvaluatesCanonicalMergeGate(t *testing.T) {
	result, err := ExecuteFacade(FacadeRequest{
		Operation: FacadeEvaluatePR,
		Snapshot: mergegate.PullRequest{
			Open: true, CIGreen: true, ChecksPresent: true, Approvals: 1,
			RequiredApprovals: 1, ThreadsResolved: true, AutoMergeIntent: true,
			Title: "feat(facade): exercise canonical gate",
		},
	})
	if err != nil || result.Decision == nil || !result.Decision.Allowed {
		t.Fatalf("unexpected gate result: %+v err=%v", result, err)
	}
}

func TestUnifiedFacadeValidatesOneJSONEnvelope(t *testing.T) {
	result, err := ExecuteFacade(FacadeRequest{
		Operation: FacadeEvaluateJSON,
		JSONInput: "{\"repo\":\"org/repo\",\"id\":\"7\",\"title\":\"fix\",\"open\":true} {}",
	})
	if err != nil || result.ExitCode != 2 {
		t.Fatalf("unexpected JSON result: %+v err=%v", result, err)
	}
	if !strings.Contains(result.JSONOutput, "exactly one JSON object") {
		t.Fatalf("unexpected response: %s", result.JSONOutput)
	}
}

func TestUnifiedFacadeRunsBisectionAndRetry(t *testing.T) {
	prs := []PR{{ID: "1"}, {ID: "2"}, {ID: "3"}, {ID: "4"}}
	bisected, err := ExecuteFacade(FacadeRequest{
		Operation:    FacadeBisectBatch,
		PullRequests: prs,
		TestBatch: func(batch []PR) bool {
			return len(batch) < 3
		},
	})
	if err != nil || bisected.FailingPR == nil || bisected.FailingPR.ID != "3" {
		t.Fatalf("unexpected bisection result: %+v err=%v", bisected, err)
	}

	retry, err := ExecuteFacade(FacadeRequest{
		Operation:        FacadePlanRetry,
		RetryPolicy:      RetryPolicy{BaseDelay: time.Second, MaxDelay: 8 * time.Second, MaxAttempts: 4},
		Attempt:           3,
		ServerRetryAfter:  0,
	})
	if err != nil || retry.Retry == nil || !retry.Retry.Retry || retry.Retry.Delay != 4*time.Second {
		t.Fatalf("unexpected retry result: %+v err=%v", retry, err)
	}
}

func TestUnifiedFacadeRejectsUnknownCommandAndMissingCallback(t *testing.T) {
	if _, err := ExecuteFacade(FacadeRequest{Operation: "unknown"}); err == nil {
		t.Fatal("unknown facade operation must fail")
	}
	if _, err := ExecuteFacade(FacadeRequest{Operation: FacadeBisectBatch}); err == nil {
		t.Fatal("missing bisection callback must fail")
	}
}
