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

const maxEvaluateRequestBytes = 1 << 20

type PR struct {
	Repo  string
	ID    string
	Title string
}

type decisionRequest struct {
	Repo              *string  `json:"repo"`
	ID                *string  `json:"id"`
	Title             *string  `json:"title"`
	Draft             *bool    `json:"draft"`
	Open              *bool    `json:"open"`
	CIGreen           *bool    `json:"ci_green"`
	ChecksPresent     *bool    `json:"checks_present"`
	Approvals         *int     `json:"approvals"`
	RequiredApprovals *int     `json:"required_approvals"`
	ThreadsResolved   *bool    `json:"threads_resolved"`
	AutoMergeIntent   *bool    `json:"auto_merge_intent"`
	Labels            []string `json:"labels"`
}

type commandResult struct {
	Schema   string                  `json:"schema"`
	OK       bool                    `json:"ok"`
	Decision *mergegate.GateDecision `json:"decision,omitempty"`
	Error    *string                 `json:"error,omitempty"`
}

const commandResultSchema = "sam.merge-decision.v1"
const maxCommandInputBytes = 1 << 20

func encodeCommandResult(output io.Writer, result commandResult) int {
	encoder := json.NewEncoder(output)
	encoder.SetEscapeHTML(false)
	if err := encoder.Encode(result); err != nil {
		return 2
	}
	return 0
}

func writeCommandError(output io.Writer, message string) int {
	return encodeCommandResult(output, commandResult{
		Schema: commandResultSchema,
		OK:     false,
		Error:  &message,
	})
}

// evaluateCommand accepts one bounded, strict JSON request and delegates all
// eligibility semantics to the canonical pure merge gate.
func evaluateCommand(input io.Reader, output io.Writer) int {
	if input == nil || output == nil {
		return 2
	}

	decoder := json.NewDecoder(io.LimitReader(input, maxCommandInputBytes))
	decoder.DisallowUnknownFields()

	var request decisionRequest
	if err := decoder.Decode(&request); err != nil {
		return writeCommandError(output, fmt.Sprintf("invalid request JSON: %v", err))
	}
	var trailing any
	if err := decoder.Decode(&trailing); err != io.EOF {
		return writeCommandError(output, "request must contain exactly one JSON object")
	}

	if request.Repo == nil || request.ID == nil || request.Title == nil ||
		request.Draft == nil || request.Open == nil || request.CIGreen == nil ||
		request.ChecksPresent == nil || request.Approvals == nil ||
		request.RequiredApprovals == nil || request.ThreadsResolved == nil ||
		request.AutoMergeIntent == nil || request.Labels == nil {
		return writeCommandError(output, "request is missing required fields")
	}

	repository := strings.TrimSpace(*request.Repo)
	repositoryParts := strings.Split(repository, "/")
	if len(repositoryParts) != 2 || repositoryParts[0] == "" || repositoryParts[1] == "" {
		return writeCommandError(output, "repo must use owner/name form")
	}
	if strings.TrimSpace(*request.ID) == "" || strings.TrimSpace(*request.Title) == "" {
		return writeCommandError(output, "id and title must not be empty")
	}
	if *request.Approvals < 0 || *request.RequiredApprovals < 0 {
		return writeCommandError(output, "approval counts must be non-negative")
	}
	if len(request.Labels) > 64 {
		return writeCommandError(output, "labels must contain no more than 64 entries")
	}

	snapshot := mergegate.PullRequest{
		Repo:              repository,
		ID:                strings.TrimSpace(*request.ID),
		Title:             strings.TrimSpace(*request.Title),
		Draft:             *request.Draft,
		Open:              *request.Open,
		CIGreen:           *request.CIGreen,
		ChecksPresent:     *request.ChecksPresent,
		Approvals:         *request.Approvals,
		RequiredApprovals: *request.RequiredApprovals,
		ThreadsResolved:   *request.ThreadsResolved,
		AutoMergeIntent:   *request.AutoMergeIntent,
		Labels:            append([]string(nil), request.Labels...),
	}
	decision := mergegate.EvaluateCanQueue(snapshot)
	result := commandResult{
		Schema:   commandResultSchema,
		OK:       true,
		Decision: &decision,
	}
	encodeStatus := encodeCommandResult(output, result)
	if encodeStatus != 0 {
		return encodeStatus
	}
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
	fmt.Printf("SAM queue gate: %+v\n", mergegate.EvaluateCanQueue(policy))
}
