package main

import (
	"io"
	"time"

	"github.com/Ivan-VHS/SAM/cmd/mq-orchestrator/internal/mergegate"
)

// EvaluatePR runs the one canonical merge-eligibility policy.
func EvaluatePR(snapshot mergegate.PullRequest) mergegate.GateDecision {
	return mergegate.EvaluateCanQueue(snapshot)
}

// EvaluateJSON routes the CLI/API JSON contract through its shared validator.
func EvaluateJSON(input io.Reader, output io.Writer) int {
	return evaluateCommand(input, output)
}

// IsolateFailingPR delegates bounded queue-prefix bisection to the canonical helper.
func IsolateFailingPR(prs []PR, testFn func(batch []PR) bool) (*PR, int, error) {
	return BisectBatch(prs, testFn)
}

// PlanRetry delegates bounded retry scheduling to the shared RetryPolicy.
func PlanRetry(policy RetryPolicy, attempt int, retryAfter time.Duration) (RetryDecision, error) {
	return policy.Decide(attempt, retryAfter)
}
