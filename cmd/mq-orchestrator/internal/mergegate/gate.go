package mergegate

import "strings"

// PullRequest is the immutable eligibility snapshot consumed by the pure gate.
type PullRequest struct {
	Repo              string
	ID                string
	Title             string
	Draft             bool
	Open              bool
	CIGreen           bool
	ChecksPresent     bool
	Approvals         int
	RequiredApprovals int
	ThreadsResolved   bool
	AutoMergeIntent   bool
	Labels            []string
}

type GateDecision struct {
	Allowed bool
	Reason  string
}

var blockingLabels = map[string]struct{}{
	"do-not-merge": {}, "wip": {}, "hold": {}, "security-review-pending": {},
}

// EvaluateCanQueue is deliberately pure: missing evidence always denies queueing.
func EvaluateCanQueue(pr PullRequest) GateDecision {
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
	if strings.TrimSpace(title) != title || title == "" {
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
