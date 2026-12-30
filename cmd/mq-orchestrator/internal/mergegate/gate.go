package mergegate

import (
	"strings"
	"unicode"
)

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
		normalized := strings.ToLower(strings.TrimSpace(label))
		if _, blocked := blockingLabels[normalized]; blocked {
			return GateDecision{Reason: "blocked by label: " + label}
		}
	}
	if !isConventionalTitle(pr.Title) {
		return GateDecision{Reason: "title does not follow Conventional Commits"}
	}
	return GateDecision{Allowed: true, Reason: "all queue gates passed"}
}

func isConventionalTitle(title string) bool {
	if title == "" || strings.TrimSpace(title) != title || strings.ContainsAny(title, "\r\n") {
		return false
	}
	separator := strings.Index(title, ": ")
	if separator < 1 || separator+2 >= len(title) {
		return false
	}

	header := title[:separator]
	subject := title[separator+2:]
	if subject == "" || strings.TrimSpace(subject) != subject {
		return false
	}

	// Conventional Commit scopes are optional but, when present, must be a
	// single balanced pair with a non-empty, whitespace-free value.
	if strings.HasSuffix(header, "!") {
		header = strings.TrimSuffix(header, "!")
	}
	typeName := header
	if open := strings.IndexByte(header, '('); open >= 0 {
		if !strings.HasSuffix(header, ")") || open == 0 {
			return false
		}
		scope := header[open+1 : len(header)-1]
		if scope == "" || strings.ContainsAny(scope, "()!:") {
			return false
		}
		for _, character := range scope {
			if unicode.IsSpace(character) || unicode.IsControl(character) {
				return false
			}
		}
		typeName = header[:open]
	} else if strings.ContainsAny(header, ")!:") {
		return false
	}

	switch typeName {
	case "feat", "fix", "chore", "perf", "refactor", "test", "docs", "ci", "revert":
		return true
	default:
		return false
	}
}
