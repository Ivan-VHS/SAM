package main

import (
	"bytes"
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

func TestUnifiedFacadeEchoesRequestIDAndRejectsOversizedJSON(t *testing.T) {
	input := strings.NewReader("{\"request_id\":\"req-abc-17\",\"repo\":\"org/repo\",\"id\":\"7\",\"title\":\"fix\",\"open\":true}")
	var output bytes.Buffer
	code := EvaluateJSON(input, &output)
	if code != 2 {
		t.Fatalf("expected policy denial, got %d", code)
	}
	if !strings.Contains(output.String(), "\"request_id\":\"req-abc-17\"") {
		t.Fatalf("request identifier was not preserved: %s", output.String())
	}

	oversized := strings.NewReader("{\"repo\":\"org/repo\",\"id\":\"7\",\"title\":\"" +
		strings.Repeat("x", (1<<20)+16) + "\",\"open\":true}")
	output.Reset()
	code = EvaluateJSON(oversized, &output)
	if code != 2 || !strings.Contains(output.String(), "1 MiB limit") {
		t.Fatalf("oversized request was not rejected: code=%d output=%s", code, output.String())
	}
}

func TestUnifiedFacadeRejectsOversizedBisectionBatch(t *testing.T) {
	prs := make([]PR, 4097)
	if _, _, err := BisectBatch(prs, func(batch []PR) bool { return true }); err == nil {
		t.Fatal("oversized batch must be rejected before invoking the oracle")
	}
}
