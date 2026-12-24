package knowledgebridge

import (
	"strings"
	"testing"
)

func validRIFTRecord() MementoRecord {
	return MementoRecord{
		Schema: RIFTRecordSchema,
		ID: "rift-snapshot-01",
		Kind: "snapshot",
		State: "active",
		Revision: 2,
		References: []string{"doc:architecture", "repo:Ivan-VHS/SAM"},
	}
}

func validDecisionRecord() DecisionRecord {
	return DecisionRecord{
		Schema: DecisionRecordSchema,
		ID: "decision-042",
		Title: "Adopt the unified context bridge",
		State: "accepted",
		Revision: 3,
		Alternatives: []string{"keep systems isolated", "use a shared versioned bridge"},
		EvidenceRefs: []string{"doc:architecture", "repo:Ivan-VHS/SAM"},
	}
}

func validDecisionLink() DecisionLink {
	return DecisionLink{
		Schema: DecisionLinkSchema,
		ID: "link-01",
		RIFTRecordID: "rift-snapshot-01",
		DecisionID: "decision-042",
		EvidenceRefs: []string{"doc:architecture"},
		Revision: 1,
		Proof: &ProofResult{
			Schema: ProofResultSchema,
			Outcome: "PROVEN",
			ClaimSHA256: strings.Repeat("a", 64),
			EvidenceSHA256: strings.Repeat("b", 64),
			StepBudget: 1000,
		},
	}
}

func TestDecisionLinkRequiresSharedEvidenceAndMatchingIdentities(t *testing.T) {
	record := validRIFTRecord()
	decision := validDecisionRecord()
	link := validDecisionLink()
	if err := link.Validate(record, decision); err != nil {
		t.Fatalf("valid link rejected: %v", err)
	}

	link.EvidenceRefs = []string{"missing:reference"}
	if err := link.Validate(record, decision); err == nil {
		t.Fatal("link must reject evidence absent from either source record")
	}

	link = validDecisionLink()
	link.DecisionID = "different-decision"
	if err := link.Validate(record, decision); err == nil {
		t.Fatal("link must reject mismatched decision identity")
	}
}

func TestProofAdmissionIsStrictlyThreeValued(t *testing.T) {
	for _, outcome := range []string{"PROVEN", "REFUTED", "UNKNOWN"} {
		link := validDecisionLink()
		link.Proof.Outcome = outcome
		if err := link.Validate(validRIFTRecord(), validDecisionRecord()); err != nil {
			t.Fatalf("%s proof should be a valid recorded outcome: %v", outcome, err)
		}
		if got, want := link.ProofAdmitted(), outcome == "PROVEN"; got != want {
			t.Fatalf("%s admission = %t, want %t", outcome, got, want)
		}
	}
}

func TestRepositoryGraphValidatesIdentityAndEdges(t *testing.T) {
	nodes := []RepositoryNode{
		{ID: "SAM", State: "active", Revision: 1, Ref: "repo:Ivan-VHS/SAM"},
		{ID: "Reaper", State: "active", Revision: 2, Ref: "repo:Ivan-VHS/Reaper"},
	}
	edges := []RepositoryEdge{{From: "SAM", To: "Reaper", Kind: "derived_from"}}
	if err := ValidateRepositoryGraph(nodes, edges); err != nil {
		t.Fatalf("valid graph rejected: %v", err)
	}
	if err := ValidateRepositoryGraph(nodes, []RepositoryEdge{{From: "SAM", To: "SAM", Kind: "depends_on"}}); err == nil {
		t.Fatal("self-edge must be rejected")
	}
	if err := ValidateRepositoryGraph(nodes, []RepositoryEdge{{From: "SAM", To: "missing", Kind: "depends_on"}}); err == nil {
		t.Fatal("edge to unknown node must be rejected")
	}
}

func TestNQLPlanIsBoundedAndReadOriented(t *testing.T) {
	plan := QueryPlan{
		Schema: QueryPlanSchema,
		ID: "plan-01",
		Source: "repository_nodes",
		Operation: "explain",
		Projections: []string{"id", "state"},
		Limit: 500,
	}
	if err := plan.Validate(); err != nil {
		t.Fatalf("valid NQL plan rejected: %v", err)
	}
	plan.Operation = "execute"
	if err := plan.Validate(); err == nil {
		t.Fatal("unsupported operation must be rejected")
	}
	plan.Operation = "select"
	plan.Limit = maxQueryPlanLimit + 1
	if err := plan.Validate(); err == nil {
		t.Fatal("oversized query limit must be rejected")
	}
}

func TestYNQRecordChecksRequiredTypesAndUnknownFields(t *testing.T) {
	schema := []YNQField{
		{Name: "title", Kind: "text", Required: true},
		{Name: "revision", Kind: "number", Required: true},
		{Name: "accepted", Kind: "boolean", Required: false},
	}
	valid := map[string]any{"title": "Decision", "revision": 2, "accepted": true}
	if err := ValidateYNQRecord(schema, valid); err != nil {
		t.Fatalf("valid YNQ record rejected: %v", err)
	}
	if err := ValidateYNQRecord(schema, map[string]any{"title": "Decision"}); err == nil {
		t.Fatal("missing required field must be rejected")
	}
	if err := ValidateYNQRecord(schema, map[string]any{"title": "Decision", "revision": "two"}); err == nil {
		t.Fatal("type mismatch must be rejected")
	}
	if err := ValidateYNQRecord(schema, map[string]any{"title": "Decision", "revision": 2, "unknown": true}); err == nil {
		t.Fatal("undeclared field must be rejected")
	}
}
