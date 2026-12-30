package mergegate

import "testing"

func eligiblePR() PullRequest {
	return PullRequest{
		Repo: "Ivan-VHS/SAM", ID: "PR-1", Title: "feat(queue): test",
		Open: true, CIGreen: true, ChecksPresent: true,
		Approvals: 1, RequiredApprovals: 1, ThreadsResolved: true,
		AutoMergeIntent: true,
	}
}

func TestEvaluateCanQueue(t *testing.T) {
	if got := EvaluateCanQueue(eligiblePR()); !got.Allowed {
		t.Fatalf("eligible PR rejected: %s", got.Reason)
	}
	cases := []struct {
		name string
		edit func(*PullRequest)
	}{
		{"draft", func(p *PullRequest) { p.Draft = true }},
		{"closed", func(p *PullRequest) { p.Open = false }},
		{"missing checks", func(p *PullRequest) { p.ChecksPresent = false }},
		{"red checks", func(p *PullRequest) { p.CIGreen = false }},
		{"no approval", func(p *PullRequest) { p.Approvals = 0 }},
		{"unresolved threads", func(p *PullRequest) { p.ThreadsResolved = false }},
		{"no intent", func(p *PullRequest) { p.AutoMergeIntent = false }},
		{"blocking label", func(p *PullRequest) { p.Labels = []string{"WIP"} }},
		{"padded blocking label", func(p *PullRequest) { p.Labels = []string{"  WIP  "} }},
		{"bad title", func(p *PullRequest) { p.Title = "quick fix" }},
	}
	for _, tc := range cases {
		t.Run(tc.name, func(t *testing.T) {
			candidate := eligiblePR()
			tc.edit(&candidate)
			if got := EvaluateCanQueue(candidate); got.Allowed {
				t.Fatalf("expected rejection, got %+v", got)
			}
		})
	}
}

func TestConventionalTitleScopesAndBreakingChanges(t *testing.T) {
	for _, title := range []string{"feat(queue): plan", "fix!: reject stale evidence", "refactor(gate)!: tighten checks", "feat(scope-1)!: breaking change"} {
		if !isConventionalTitle(title) {
			t.Errorf("expected accepted Conventional Commit title: %q", title)
		}
	}
	for _, title := range []string{" feat: edge", "feat:", "quick fix", "feat(scope: bad): title", "feat(scope with space): title", "feat(one)(two): title", "feat(scope!!): title", "feat:no separator space", "feat: trailing space ", "feat: line one\nline two"} {
		if isConventionalTitle(title) {
			t.Errorf("expected rejected title: %q", title)
		}
	}
}
