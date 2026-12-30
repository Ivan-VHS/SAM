package main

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
	pr := eligiblePR()
	if got := EvaluateCanQueue(pr); !got.Allowed {
		t.Fatalf("eligible PR rejected: %s", got.Reason)
	}
	cases := []struct {
		name string
		edit func(*PullRequest)
	}{
		{"missing repository", func(p *PullRequest) { p.Repo = "" }},
		{"malformed repository", func(p *PullRequest) { p.Repo = "Ivan-VHS" }},
		{"missing PR identity", func(p *PullRequest) { p.ID = "" }},
		{"malformed PR identity", func(p *PullRequest) { p.ID = "PR 1" }},
		{"draft", func(p *PullRequest) { p.Draft = true }},
		{"closed", func(p *PullRequest) { p.Open = false }},
		{"missing checks", func(p *PullRequest) { p.ChecksPresent = false }},
		{"red checks", func(p *PullRequest) { p.CIGreen = false }},
		{"no approval", func(p *PullRequest) { p.Approvals = 0 }},
		{"unresolved threads", func(p *PullRequest) { p.ThreadsResolved = false }},
		{"no intent", func(p *PullRequest) { p.AutoMergeIntent = false }},
		{"blocking label", func(p *PullRequest) { p.Labels = []string{"WIP"} }},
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

func TestValidateUniquePullRequestBatch(t *testing.T) {
	first := eligiblePR()
	second := eligiblePR()
	second.ID = "PR-2"
	if err := ValidateUniquePullRequestBatch([]PullRequest{first, second}); err != nil {
		t.Fatalf("distinct pull requests rejected: %v", err)
	}

	duplicate := first
	duplicate.Repo = "ivan-vhs/sam"
	duplicate.ID = "pr-1"
	if err := ValidateUniquePullRequestBatch([]PullRequest{first, duplicate}); err == nil {
		t.Fatal("case-insensitive duplicate identity was accepted")
	}

	otherRepository := first
	otherRepository.Repo = "Ivan-VHS/DAK"
	if err := ValidateUniquePullRequestBatch([]PullRequest{first, otherRepository}); err != nil {
		t.Fatalf("same PR id in another repository rejected: %v", err)
	}
}

func TestBisectBatchFindsFirstFailingPrefixBoundary(t *testing.T) {
	batch := []PR{{ID: "1"}, {ID: "2"}, {ID: "3"}, {ID: "4"}}
	got, _, err := BisectBatch(batch, func(items []PR) bool {
		for _, item := range items {
			if item.ID == "3" { return false }
		}
		return true
	})
	if err != nil || got == nil || got.ID != "3" {
		t.Fatalf("expected PR 3, got %+v, err=%v", got, err)
	}
}

func TestBisectBatchReturnsNilWhenBatchPasses(t *testing.T) {
	batch := []PR{{ID: "1"}, {ID: "2"}}
	got, steps, err := BisectBatch(batch, func([]PR) bool { return true })
	if err != nil || got != nil || steps != 1 {
		t.Fatalf("expected clean batch, got %+v, steps=%d, err=%v", got, steps, err)
	}
}

func TestBisectBatchRejectsNilOracle(t *testing.T) {
	if _, _, err := BisectBatch(nil, nil); err == nil {
		t.Fatal("expected nil oracle error")
	}
}

func TestEvaluateCommandEmitsVersionedDecision(t *testing.T) {
	input := `{"repo":"Ivan-VHS/SAM","id":"42","title":"feat(queue): add canonical gate","draft":false,"open":true,"ci_green":true,"checks_present":true,"approvals":1,"required_approvals":1,"threads_resolved":true,"auto_merge_intent":true,"labels":[]}`
	var output bytes.Buffer
	if code := evaluateCommand(strings.NewReader(input), &output); code != 0 {
		t.Fatalf("expected eligible request, exit=%d, output=%s", code, output.String())
	}
	var result commandResult
	if err := json.Unmarshal(output.Bytes(), &result); err != nil {
		t.Fatalf("invalid JSON result: %v", err)
	}
	if result.Schema != "sam.merge-decision.v1" || !result.OK || result.Decision == nil || !result.Decision.Allowed {
		t.Fatalf("unexpected result: %+v", result)
	}
}

func TestEvaluateCommandUsesCanonicalGateForMissingIntent(t *testing.T) {
	input := `{"repo":"Ivan-VHS/SAM","id":"43","title":"feat(queue): missing opt-in","draft":false,"open":true,"ci_green":true,"checks_present":true,"approvals":1,"required_approvals":1,"threads_resolved":true,"auto_merge_intent":false,"labels":[]}`
	var output bytes.Buffer
	if code := evaluateCommand(strings.NewReader(input), &output); code != 2 {
		t.Fatalf("expected blocked request exit 2, got %d", code)
	}
	var result commandResult
	if err := json.Unmarshal(output.Bytes(), &result); err != nil {
		t.Fatalf("invalid JSON result: %v", err)
	}
	if !result.OK || result.Decision == nil || result.Decision.Allowed ||
		result.Decision.Reason != "auto-merge intent is missing" {
		t.Fatalf("unexpected policy result: %+v", result)
	}
}

func TestEvaluateCommandRejectsUnknownAndMalformedFields(t *testing.T) {
	for _, input := range []string{
		`{"repo":"x","id":"1","title":"feat: x","unknown":true}`,
		`{"repo":"","id":"1","title":"feat: x"}`,
			`{"repo":"x","id":"1","title":"feat: x"} {}`,
	} {
		var output bytes.Buffer
		if code := evaluateCommand(strings.NewReader(input), &output); code != 2 {
			t.Fatalf("expected invalid request exit 2, got %d for %s", code, input)
		}
		var result commandResult
		if err := json.Unmarshal(output.Bytes(), &result); err != nil {
			t.Fatalf("invalid error JSON: %v", err)
		}
		if result.OK || result.Error == nil || result.Schema != "sam.merge-decision.v1" {
			t.Fatalf("unexpected error result: %+v", result)
		}
	}
}


func TestEvaluateCommandRejectsOversizedInput(t *testing.T) {
	input := strings.NewReader(strings.Repeat("x", maxEvaluateRequestBytes+1))
	var output bytes.Buffer
	if code := evaluateCommand(input, &output); code != 2 {
		t.Fatalf("expected oversized input exit 2, got %d", code)
	}

	var result commandResult
	if err := json.Unmarshal(output.Bytes(), &result); err != nil {
		t.Fatalf("invalid error JSON: %v", err)
	}
	if result.OK || result.Error == nil || !strings.Contains(*result.Error, "1 MiB") {
		t.Fatalf("unexpected oversized-input result: %+v", result)
	}
}
