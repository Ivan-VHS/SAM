package main

import (
	"bytes"
	"encoding/json"
	"errors"
	"fmt"
	"io"
	"strings"

	"github.com/Ivan-VHS/SAM/cmd/mq-orchestrator/internal/mergegate"
)

const mergeDecisionSchema = "sam.merge-decision.v1"

type PR struct {
	Repo  string
	ID    string
	Title string
}

type commandRequest struct {
	Repo              string   `json:"repo"`
	ID                string   `json:"id"`
	Title             string   `json:"title"`
	Draft             bool     `json:"draft"`
	Open              bool     `json:"open"`
	CIGreen           bool     `json:"ci_green"`
	ChecksPresent     bool     `json:"checks_present"`
	Approvals         int      `json:"approvals"`
	RequiredApprovals int      `json:"required_approvals"`
	ThreadsResolved   bool     `json:"threads_resolved"`
	AutoMergeIntent   bool     `json:"auto_merge_intent"`
	Labels            []string `json:"labels"`
}

type commandResult struct {
	Schema   string                    `json:"schema"`
	OK       bool                      `json:"ok"`
	Decision *mergegate.GateDecision   `json:"decision,omitempty"`
	Error    *string                   `json:"error,omitempty"`
}

func writeCommandResult(output io.Writer, result commandResult) {
	encoder := json.NewEncoder(output)
	encoder.SetEscapeHTML(false)
	_ = encoder.Encode(result)
}

// evaluateCommand validates one JSON snapshot, delegates eligibility to the
// canonical pure merge gate, and emits a versioned machine-readable decision.
func evaluateCommand(input io.Reader, output io.Writer) int {
	decoder := json.NewDecoder(io.LimitReader(input, 1<<20))
	decoder.DisallowUnknownFields()

	var request commandRequest
	if err := decoder.Decode(&request); err != nil {
		message := "invalid request: " + err.Error()
		writeCommandResult(output, commandResult{
			Schema: mergeDecisionSchema,
			OK:     false,
			Error:  &message,
		})
		return 2
	}

	var trailing any
	if err := decoder.Decode(&trailing); err != io.EOF {
		message := "invalid request: exactly one JSON object is required"
		if err != nil {
			message = "invalid request: " + err.Error()
		}
		writeCommandResult(output, commandResult{
			Schema: mergeDecisionSchema,
			OK:     false,
			Error:  &message,
		})
		return 2
	}

	if strings.TrimSpace(request.Repo) == "" ||
		strings.TrimSpace(request.ID) == "" ||
		strings.TrimSpace(request.Title) == "" {
		message := "repo, id and title must be non-empty strings"
		writeCommandResult(output, commandResult{
			Schema: mergeDecisionSchema,
			OK:     false,
			Error:  &message,
		})
		return 2
	}
	if request.Approvals < 0 || request.RequiredApprovals < 0 {
		message := "approval counts cannot be negative"
		writeCommandResult(output, commandResult{
			Schema: mergeDecisionSchema,
			OK:     false,
			Error:  &message,
		})
		return 2
	}

	decision := mergegate.EvaluateCanQueue(mergegate.PullRequest{
		Repo:              request.Repo,
		ID:                request.ID,
		Title:             request.Title,
		Draft:             request.Draft,
		Open:              request.Open,
		CIGreen:           request.CIGreen,
		ChecksPresent:     request.ChecksPresent,
		Approvals:         request.Approvals,
		RequiredApprovals: request.RequiredApprovals,
		ThreadsResolved:   request.ThreadsResolved,
		AutoMergeIntent:   request.AutoMergeIntent,
		Labels:            request.Labels,
	})
	writeCommandResult(output, commandResult{
		Schema:   mergeDecisionSchema,
		OK:       true,
		Decision: &decision,
	})
	if !decision.Allowed {
		return 2
	}
	return 0
}

// BisectBatch isolates one failing item when testFn is monotonic for queue prefixes.
// It returns an error instead of guessing when the input or oracle is invalid.
func BisectBatch(prs []PR, testFn func(batch []PR) bool) (*PR, int, error) {
	if testFn == nil {
		return nil, 0, errors.New("test function is required")
	}
	if len(prs) == 0 {
		return nil, 0, nil
	}
	if testFn(prs) {
		return nil, 1, nil
	}
	low, high, steps := 0, len(prs)-1, 1
	for low < high {
		mid := low + (high-low)/2
		steps++
		if testFn(prs[:mid+1]) {
			low = mid + 1
		} else {
			high = mid
		}
	}
	// Verify the isolated prefix boundary; a non-monotonic oracle must not be trusted.
	if !testFn(prs[:low]) || testFn(prs[:low+1]) {
		return nil, steps, errors.New("test oracle is not monotonic across queue prefixes")
	}
	return &prs[low], steps, nil
}

func main() {
	if len(os.Args) > 1 && os.Args[1] == "evaluate" {
		os.Exit(evaluateCommand(os.Stdin, os.Stdout))
	}

	policy := mergegate.PullRequest{
		Open: true, CIGreen: true, ChecksPresent: true, Approvals: 1,
		RequiredApprovals: 1, ThreadsResolved: true, AutoMergeIntent: true,
		Title: "feat(queue): add speculative planner",
	}
	fmt.Println("SAM queue gate:", mergegate.EvaluateCanQueue(policy))
}
