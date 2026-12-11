package main

import (
	"errors"
	"fmt"
	"sort"
	"strings"
)

type PullRequest struct {
	Repo             string
	ID               string
	Title            string
	Draft            bool
	Open             bool
	CIGreen          bool
	ChecksPresent    bool
	Approvals        int
	RequiredApprovals int
	ThreadsResolved  bool
	AutoMergeIntent  bool
	Labels           []string
}

type GateDecision struct {
	Allowed bool
	Reason  string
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

func sortedLabels(labels []string) []string {
	result := append([]string(nil), labels...)
	sort.Strings(result)
	return result
}

func main() {
	policy := PullRequest{
		Repo: "Ivan-VHS/SAM", ID: "demo-queue-1",
		Open: true, CIGreen: true, ChecksPresent: true, Approvals: 1,
		RequiredApprovals: 1, ThreadsResolved: true, AutoMergeIntent: true,
		Title: "feat(queue): add speculative planner",
	}
	fmt.Printf("SAM queue gate: %+v\n", EvaluateCanQueue(policy))
}
