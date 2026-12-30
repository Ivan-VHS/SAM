package agency

import (
	"errors"
	"testing"
)

func TestUndoPreviewAndExport(t *testing.T) {
	w := NewWorkspace(map[string]string{"target": "main"})
	first, err := w.Commit(map[string]string{"target": "release"}, nil, "human", "set target", 1, 0)
	if err != nil { t.Fatal(err) }
	token := w.Preview(map[string]string{"target": "candidate"}, nil)
	if w.State["target"] != "release" { t.Fatal("preview mutated committed state") }
	if _, err = w.AcceptPreview(token, "human", 2); err != nil { t.Fatal(err) }
	if _, err = w.Restore(first, "human", 3); err != nil { t.Fatal(err) }
	if w.State["target"] != "release" { t.Fatal("restore did not recover selected revision") }
	data, err := w.ExportOpen()
	if err != nil { t.Fatal(err) }
	restored, err := ImportOpen(data)
	if err != nil { t.Fatal(err) }
	if !equal(restored.State, w.State) { t.Fatal("round trip changed state") }
}

func TestStalePreviewAndIntegrity(t *testing.T) {
	w := NewWorkspace(map[string]string{})
	token := w.Preview(map[string]string{"x": "draft"}, nil)
	_, _ = w.Commit(map[string]string{"y": "new"}, nil, "human", "edit", 1, 0)
	if _, err := w.AcceptPreview(token, "human", 2); !errors.Is(err, ErrStale) { t.Fatalf("expected stale, got %v", err) }
	data, _ := w.ExportOpen()
	for i := range data { if data[i] == 'n' { data[i] = 'm'; break } }
	if _, err := ImportOpen(data); err == nil { t.Fatal("tampered export accepted") }
}

func TestQueueExplainAndConfirmation(t *testing.T) {
	facts := GateFacts{Open:true, ConventionalTitle:true, ChecksPresent:true, ChecksGreen:true,
		ApprovalCount:1, RequiredApprovals:1, ReviewsResolved:true, AutoMergeIntent:true,
		RepositoryPolicyKnown:true}
	if got := EvaluateQueue(facts); !got.Eligible { t.Fatalf("unexpected gate block: %v", got.Reasons) }
	facts.ChecksPresent = false
	if got := EvaluateQueue(facts); got.Eligible || len(got.Reasons) == 0 { t.Fatal("missing checks must fail closed") }
	proposal, err := NewProposal("p1", "enable-automerge", "Request GitHub auto-merge", true)
	if err != nil { t.Fatal(err) }
	if err := proposal.Confirm(false); !errors.Is(err, ErrNeedsHuman) { t.Fatalf("expected confirmation gate: %v", err) }
	if err := proposal.Confirm(true); err != nil { t.Fatal(err) }
	report := Explain("blocked", []Factor{{Name:"checks", Source:"check-run-3", Weight:-9}})
	if report["evidence_sources"].([]string)[0] != "check-run-3" { t.Fatal("missing evidence source") }
}

func TestSharedStateAttentionPrivacyAndMemory(t *testing.T) {
	shared := SharedState{}
	if err := shared.Merge(SharedOperation{Key:"reviewer", Value:"amy", Actor:"amy", Clock:4}); err != nil { t.Fatal(err) }
	if err := shared.Merge(SharedOperation{Key:"reviewer", Value:"zoe", Actor:"zoe", Clock:4}); err != nil { t.Fatal(err) }
	if shared["reviewer"].Value != "zoe" { t.Fatal("merge tie-break must be deterministic") }
	budget := AttentionBudget{}
	if !budget.Admit("day-1", 1, false) || budget.Admit("day-1", 1, false) || !budget.Admit("day-1", 1, true) { t.Fatal("attention budget failed") }
	ledger := PrivacyLedger{}
	_ = ledger.Record(PrivacyReceipt{Subject:"session", DataClass:"repository-list", Purpose:"review", Destination:"local", AtMS:1})
	if len(ledger.Inspect("session")) != 1 { t.Fatal("receipt missing") }
	ledger.Forget("session")
	if len(ledger.Inspect("session")) != 0 { t.Fatal("privacy erasure failed") }
	memory := MemoryStore{}
	_ = memory.Put("repo", Memory{Value:"SAM", Subject:"session", Scope:"project", Consumer:"reviewer", ExpiresMS:50})
	if value, ok := memory.Recall("repo", "project", "reviewer", 20); !ok || value != "SAM" { t.Fatal("scoped memory failed") }
	if _, ok := memory.Recall("repo", "project", "other", 20); ok { t.Fatal("cross-consumer access allowed") }
	memory.ForgetSubject("session")
	if _, ok := memory.Recall("repo", "project", "reviewer", 20); ok { t.Fatal("forgotten memory remains") }
}

func TestActionPlanAndExtensionSandbox(t *testing.T) {
	registry := NewRegistry()
	if err := registry.Register("summarize", Action{Inputs:[]string{"checks"}, Outputs:[]string{"summary"},
		Capability:"repo.read", Run:func(input map[string]string)(map[string]string,error){ return map[string]string{"summary":"all-green:"+input["checks"]},nil }}); err != nil { t.Fatal(err) }
	result, err := registry.ExecuteChain([]string{"summarize"}, map[string]string{"checks":"3"}, []string{"repo.read"})
	if err != nil || result["summary"] != "all-green:3" { t.Fatalf("chain failed: %v", err) }
	if err := ValidateExtension([]string{"repo.read","gate.explain"}, []string{"repo.read"}, []string{"repo.read"}, 8); err != nil { t.Fatal(err) }
	if err := ValidateExtension([]string{"gh.pr.merge"}, []string{"repo.read"}, []string{"repo.read"}, 8); !errors.Is(err, ErrDenied) { t.Fatal("unlisted extension action accepted") }
}
