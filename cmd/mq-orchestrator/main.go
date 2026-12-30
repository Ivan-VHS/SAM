package main

import (
	"encoding/json"
	"errors"
	"fmt"
	"io"
	"os"
	"sort"
	"strings"

	"github.com/Ivan-VHS/SAM/cmd/mq-orchestrator/internal/mergegate"
)

type PullRequest struct {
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

type GateDecision struct {
	Allowed bool   `json:"allowed"`
	Reason  string `json:"reason"`
}

type commandResult struct {
	Schema   string       `json:"schema"`
	OK       bool         `json:"ok"`
	Decision *GateDecision `json:"decision,omitempty"`
	Error    *commandError `json:"error,omitempty"`
}

type commandError struct {
	Code    string `json:"code"`
	Phase   string `json:"phase"`
	Message string `json:"message"`
}

var blockingLabels = map[string]struct{}{
	"do-not-merge": {}, "wip": {}, "hold": {}, "security-review-pending": {},
}

func validatePullRequestIdentity(pr PullRequest) string {
	if strings.TrimSpace(pr.Repo) != pr.Repo || strings.Count(pr.Repo, "/") != 1 {
		return "repository identity must be owner/name"
	}
	parts := strings.SplitN(pr.Repo, "/", 2)
	if parts[0] == "" || parts[1] == "" || parts[0] == "." || parts[0] == ".." ||
		parts[1] == "." || parts[1] == ".." {
		return "repository identity must contain a valid owner and repository"
	}
	for index, part := range parts {
		for _, character := range part {
			valid := character >= 'a' && character <= 'z' ||
				character >= 'A' && character <= 'Z' ||
				character >= '0' && character <= '9' || character == '-'
			if index == 1 {
				valid = valid || character == '_' || character == '.'
			}
			if !valid {
				return "repository identity contains an unsupported character"
			}
		}
	}
	if pr.ID == "" || strings.TrimSpace(pr.ID) != pr.ID ||
		strings.ContainsAny(pr.ID, " \t\r\n/#") {
		return "pull request identity is missing or malformed"
	}
	for _, character := range pr.ID {
		if !((character >= 'a' && character <= 'z') ||
			(character >= 'A' && character <= 'Z') ||
			(character >= '0' && character <= '9') ||
			character == '-' || character == '_' || character == '.') {
			return "pull request identity contains an unsupported character"
		}
	}
	return ""
}

// ValidateUniquePullRequestBatch rejects incomplete or repeated repository/PR identities.
func ValidateUniquePullRequestBatch(prs []PullRequest) error {
	seen := make(map[string]struct{}, len(prs))
	for index, pr := range prs {
		if reason := validatePullRequestIdentity(pr); reason != "" {
			return fmt.Errorf("pull request at index %d: %s", index, reason)
		}
		key := strings.ToLower(pr.Repo) + "#" + strings.ToLower(pr.ID)
		if _, exists := seen[key]; exists {
			return fmt.Errorf("duplicate pull request identity: %s#%s", pr.Repo, pr.ID)
		}
		seen[key] = struct{}{}
	}
	return nil
}

func EvaluateCanQueue(pr PullRequest) GateDecision {
	if reason := validatePullRequestIdentity(pr); reason != "" {
		return GateDecision{Reason: reason}
	}
	switch {
	case !pr.Open:
		return GateDecision{Reason: "pull request is not open"}
	case pr.Draft:
		return GateDecision{Reason: "draft pull request"}
	case !pr.ChecksPresent:
		return GateDecision{Reason: "required checks are missing"}
	case !pr.CIGreen:
		return GateDecision{Reason: "required checks are not green"}
	case !pr.ThreadsResolved:
		return GateDecision{Reason: "review threads are unresolved"}
	case pr.Approvals < max(1, pr.RequiredApprovals):
		return GateDecision{Reason: "human approval threshold not met"}
	case !pr.AutoMergeIntent:
		return GateDecision{Reason: "auto-merge intent is missing"}
	}
	for _, label := range pr.Labels {
		if _, blocked := blockingLabels[strings.ToLower(label)]; blocked {
			return GateDecision{Reason: "blocked by label: " + label}
		}
	}
	if !isConventionalTitle(pr.Title) {
		return GateDecision{Reason: "title does not follow Conventional Commits"}
	}
	return GateDecision{Allowed: true, Reason: "all queue gates passed"}
}

func isConventionalTitle(title string) bool {
	if strings.TrimSpace(title) != title || len(title) == 0 {
		return false
	}
	colon := strings.Index(title, ":")
	if colon < 1 || colon == len(title)-1 {
		return false
	}
	header := title[:colon]
	if strings.HasSuffix(header, "!") {
		header = strings.TrimSuffix(header, "!")
	}
	if open := strings.IndexByte(header, '('); open >= 0 {
		if !strings.HasSuffix(header, ")") || open == 0 || open == len(header)-2 {
			return false
		}
		header = header[:open]
	}
	switch header {
	case "feat", "fix", "chore", "perf", "refactor", "test", "docs", "ci", "revert":
		return true
	default:
		return false
	}
}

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
	}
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

func sortedLabels(labels []string) []string {
	result := append([]string(nil), labels...)
	sort.Strings(result)
	return result
}

func writeCommandError(output io.Writer, code, phase, message string) {
	_ = json.NewEncoder(output).Encode(commandResult{
		Schema: "sam.merge-decision.v1",
		OK: false,
		Error: &commandError{Code: code, Phase: phase, Message: message},
	})
}

// evaluateCommand is the one machine-readable policy boundary used by the
// fleet adapter. It never performs GitHub or filesystem side effects.
func evaluateCommand(input io.Reader, output io.Writer) int {
	decoder := json.NewDecoder(io.LimitReader(input, 1<<20))
	decoder.DisallowUnknownFields()
	var request PullRequest
	if err := decoder.Decode(&request); err != nil {
		writeCommandError(output, "SAM-E1001", "decode", err.Error())
		return 2
	}
	var trailing any
	if err := decoder.Decode(&trailing); err != io.EOF {
		writeCommandError(output, "SAM-E1001", "decode", "input must contain exactly one JSON object")
		return 2
	}
	if strings.TrimSpace(request.Repo) == "" || strings.TrimSpace(request.ID) == "" ||
		strings.TrimSpace(request.Title) == "" || request.Approvals < 0 ||
		request.RequiredApprovals < 0 {
		writeCommandError(output, "SAM-E1002", "validation", "repo, id, title and non-negative approval counts are required")
		return 2
	}
	decision := EvaluateCanQueue(request)
	result := commandResult{
		Schema: "sam.merge-decision.v1",
		OK: true,
		Decision: &decision,
	}
	if err := json.NewEncoder(output).Encode(result); err != nil {
		return 2
	}
	if !decision.Allowed {
		return 2
	}
	return 0
}

func main() {
	if len(os.Args) == 2 && os.Args[1] == "evaluate" {
		os.Exit(evaluateCommand(os.Stdin, os.Stdout))
	}
	if len(os.Args) == 2 && (os.Args[1] == "-h" || os.Args[1] == "--help") {
		fmt.Println("SAM merge gate")
		fmt.Println("Usage: sam-mq-orchestrator evaluate < request.json")
		fmt.Println("Reads one bounded PullRequest JSON object and emits sam.merge-decision.v1.")
		return
	}
	fmt.Fprintln(os.Stderr, "usage: sam-mq-orchestrator evaluate < request.json")
	os.Exit(2)
}
