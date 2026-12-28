package main

import (
	"bytes"
	"strings"
	"testing"
	"time"

	"github.com/Ivan-VHS/SAM/cmd/mq-orchestrator/internal/mergegate"
)

func TestFacadeEvaluatePRUsesCanonicalGate(t *testing.T) {
	decision := EvaluatePR(mergegate.PullRequest{
		Open: true, CIGreen: true, ChecksPresent: true, Approvals: 1,
		RequiredApprovals: 1, ThreadsResolved: true, AutoMergeIntent: true,
		Title: "feat(facade): exercise canonical gate",
	})
	if !decision.Allowed {
		t.Fatalf("expected eligible snapshot, got: %+v", decision)
	}
}

func TestFacadeJSONRejectsTrailingObjects(t *testing.T) {
	var output bytes.Buffer
	code := EvaluateJSON(strings.NewReader("{\"repo\":\"org/repo\",\"id\":\"7\",\"title\":\"fix\",\"open\":true} {}"), &output)
	if code != 2 {
		t.Fatalf("expected denied/invalid exit status 2, got %d", code)
	}
	if !strings.Contains(output.String(), "exactly one JSON object") {
		t.Fatalf("unexpected response: %s", output.String())
	}
}

func TestFacadeBisectionAndRetry(t *testing.T) {
	prs := []PR{{ID: "1"}, {ID: "2"}, {ID: "3"}, {ID: "4"}}
	failing, _, err := IsolateFailingPR(prs, func(batch []PR) bool {
		return len(batch) < 3
	})
	if err != nil || failing == nil || failing.ID != "3" {
		t.Fatalf("unexpected bisection: failing=%v err=%v", failing, err)
	}

	retry, err := PlanRetry(RetryPolicy{
		BaseDelay: time.Second, MaxDelay: 8 * time.Second, MaxAttempts: 4,
	}, 3, 0)
	if err != nil || !retry.Retry || retry.Delay != 4*time.Second {
		t.Fatalf("unexpected retry decision: %+v err=%v", retry, err)
	}
}
