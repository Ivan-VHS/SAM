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

const maxEvaluateRequestBytes int64 = 1 << 20

type evaluateRequest struct {
	RequestID         string   `json:"request_id"`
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
	Schema   string                `json:"schema"`
	OK        bool                  `json:"ok"`
	RequestID string                `json:"request_id,omitempty"`
	Decision *mergegate.GateDecision `json:"decision,omitempty"`
	Error    *string               `json:"error,omitempty"`
}

func writeCommandResult(output io.Writer, result commandResult) {
	encoder := json.NewEncoder(output)
	encoder.SetEscapeHTML(false)
	_ = encoder.Encode(result)
}

// evaluateCommand validates one JSON snapshot, delegates eligibility to the
// canonical pure merge gate, and emits a versioned machine-readable decision.
func evaluateCommand(input io.Reader, output io.Writer) int {
	if input == nil || output == nil {
		return 2
	}
	limited := &io.LimitedReader{R: input, N: maxEvaluateRequestBytes + 1}
	decoder := json.NewDecoder(limited)
	decoder.DisallowUnknownFields()

	var request commandRequest
	if err := decoder.Decode(&request); err != nil {
		if limited.N == 0 {
			return writeCommandError(output, "", "request exceeds the 1 MiB limit")
		}
		return writeCommandError(output, "", fmt.Sprintf("invalid request: %v", err))
	}

	var trailing any
	if err := decoder.Decode(&trailing); err != io.EOF {
		if err == nil {
			return writeCommandError(output, request.RequestID, "request must contain exactly one JSON object")
		}
		return writeCommandError(output, request.RequestID, fmt.Sprintf("invalid trailing data: %v", err))
	}

	if limited.N == 0 {
		return writeCommandError(output, request.RequestID, "request exceeds the 1 MiB limit")
	}
	if len(request.RequestID) > 128 || strings.IndexFunc(request.RequestID, func(r rune) bool {
		return r < 0x20 || r == 0x7f
	}) >= 0 {
		return writeCommandError(output, "", "request_id must contain at most 128 printable bytes")
	}
	if strings.TrimSpace(request.Repo) == "" ||
		strings.TrimSpace(request.ID) == "" ||
		strings.TrimSpace(request.Title) == "" {
		return writeCommandError(output, request.RequestID, "repo, id and title are required")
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

	result := commandResult{
		Schema:    "sam.merge-decision.v1",
		OK:        true,
		RequestID: request.RequestID,
		Decision: &decision,
	})
	if !decision.Allowed {
		return 2
	}
	return 0
}

func writeCommandError(output io.Writer, requestID, message string) int {
	result := commandResult{
		Schema:    "sam.merge-decision.v1",
		OK:        false,
		RequestID: requestID,
		Error:  &message,
	}
	if err := json.NewEncoder(output).Encode(result); err != nil {
		return 2
	}
	return 2
}

// BisectBatch isolates one failing item when testFn is monotonic for queue prefixes.
// It returns an error instead of guessing when the input or oracle is invalid.
func BisectBatch(prs []PR, testFn func(batch []PR) bool) (*PR, int, error) {
	if testFn == nil {
		return nil, 0, errors.New("test function is required")
	}
	if len(prs) > 4096 {
		return nil, 0, errors.New("bisection batch exceeds the 4096-PR limit")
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
