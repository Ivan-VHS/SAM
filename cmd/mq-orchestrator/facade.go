package main

import (
	"bytes"
	"errors"
	"strings"
	"time"

	"github.com/Ivan-VHS/SAM/cmd/mq-orchestrator/internal/mergegate"
)

// FacadeOperation selects one operation from the unified orchestration surface.
type FacadeOperation string

const (
	FacadeEvaluatePR  FacadeOperation = "evaluate_pr"
	FacadeEvaluateJSON FacadeOperation = "evaluate_json"
	FacadeBisectBatch FacadeOperation = "bisect_batch"
	FacadePlanRetry   FacadeOperation = "plan_retry"
)

// FacadeRequest contains the typed inputs for one orchestration command.
type FacadeRequest struct {
	Operation       FacadeOperation
	Snapshot        mergegate.PullRequest
	JSONInput       string
	PullRequests    []PR
	TestBatch       func(batch []PR) bool
	RetryPolicy     RetryPolicy
	Attempt         int
	ServerRetryAfter time.Duration
}

// FacadeResponse returns the result belonging to the selected command.
type FacadeResponse struct {
	Decision       *mergegate.GateDecision
	JSONOutput     string
	ExitCode       int
	FailingPR      *PR
	BisectionSteps int
	Retry          *RetryDecision
}

// ExecuteFacade is the one public command boundary for merge-gate,
// JSON validation, failure isolation and bounded retry planning.
func ExecuteFacade(request FacadeRequest) (FacadeResponse, error) {
	switch request.Operation {
	case FacadeEvaluatePR:
		decision := mergegate.EvaluateCanQueue(request.Snapshot)
		return FacadeResponse{Decision: &decision}, nil

	case FacadeEvaluateJSON:
		var output bytes.Buffer
		code := evaluateCommand(strings.NewReader(request.JSONInput), &output)
		return FacadeResponse{
			JSONOutput: output.String(),
			ExitCode:   code,
		}, nil

	case FacadeBisectBatch:
		if request.TestBatch == nil {
			return FacadeResponse{}, errors.New("bisect_batch requires a test callback")
		}
		failing, steps, err := BisectBatch(request.PullRequests, request.TestBatch)
		if err != nil {
			return FacadeResponse{BisectionSteps: steps}, err
		}
		return FacadeResponse{
			FailingPR:      failing,
			BisectionSteps: steps,
		}, nil

	case FacadePlanRetry:
		decision, err := request.RetryPolicy.Decide(
			request.Attempt, request.ServerRetryAfter,
		)
		if err != nil {
			return FacadeResponse{}, err
		}
		return FacadeResponse{Retry: &decision}, nil

	default:
		return FacadeResponse{}, errors.New("unsupported SAM facade operation")
	}
}
