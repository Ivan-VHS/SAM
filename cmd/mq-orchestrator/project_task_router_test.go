package main

import (
	"context"
	"errors"
	"strings"
	"sync"
	"testing"
	"time"
)

type fixtureProjectPayloadVerifier struct {
	err error
	calls int
}
func (verifier *fixtureProjectPayloadVerifier) VerifyLocalPayload(_ context.Context, ref, digest string, size int64) error {
	verifier.calls++
	if !strings.HasPrefix(ref, "local://") || len(digest) != 64 || size < 1 {
		return errors.New("invalid local payload fixture")
	}
	return verifier.err
}

type fixtureHandoffApprovalVerifier struct { err error; calls int }
func (verifier *fixtureHandoffApprovalVerifier) VerifyProjectHandoff(_ context.Context, envelope ProjectTaskEnvelope) error {
	verifier.calls++
	if envelope.ApprovalRef != "approval:handoff" {
		return errors.New("approval receipt is invalid")
	}
	return verifier.err
}

type fixtureProjectAdapter struct {
	mu sync.Mutex
	calls int
	result ProjectTaskResult
	err error
}
func (adapter *fixtureProjectAdapter) ExecuteProjectTask(_ context.Context, _ ProjectTaskEnvelope) (ProjectTaskResult, error) {
	adapter.mu.Lock()
	defer adapter.mu.Unlock()
	adapter.calls++
	return adapter.result, adapter.err
}

func newProjectRouterFixture(t *testing.T, dataClass string, privateAllowed bool) (*ProjectTaskRouter, *fixtureProjectPayloadVerifier, *fixtureHandoffApprovalVerifier, *fixtureProjectAdapter, ProjectTaskEnvelope) {
	t.Helper()
	now := time.Now().UTC()
	envelope := ProjectTaskEnvelope{
		Contract: projectHandoffContract, Version: 1,
		TaskID: "task-001", RequestID: "request-001",
		SourceProject: "sam", TargetProject: "ventusample",
		Capability: "music.analysis", Task: "analyze_audio", Modality: "audio",
		DataClass: dataClass, PayloadRef: "local://assets/audio/source.wav",
		PayloadSHA256: strings.Repeat("a", 64), PayloadBytes: 1024,
		RightsReference: "rights:music:approved",
		Deadline: now.Add(time.Minute), MaximumOutputBytes: 4096, MaximumMemoryBytes: 8 << 20,
	}
	adapter := &fixtureProjectAdapter{result: ProjectTaskResult{
		Contract: projectHandoffContract, Version: 1, TaskID: envelope.TaskID,
		TargetProject: envelope.TargetProject, Status: "completed",
		InputSHA256: envelope.PayloadSHA256,
		OutputRef: "local://artifacts/audio/features.json",
		OutputSHA256: strings.Repeat("b", 64), OutputBytes: 512,
		EvidenceRefs: []string{"repo:Ivan-VHS/VentuSample/docs/AUDIO_ARCHIVE_EVIDENCE_V1.md"},
		CompletedAt: now.Add(time.Second),
	}}
	payloads := &fixtureProjectPayloadVerifier{}
	approval := &fixtureHandoffApprovalVerifier{}
	router, err := NewProjectTaskRouter([]ProjectHandoffPolicy{{
		SourceProject: "sam", TargetProject: "ventusample", Capability: "music.analysis", Tasks: []string{"analyze_audio"},
		Modalities: []string{"audio", "document"}, MaximumInputBytes: 1 << 20,
		MaximumOutputBytes: 8192, MaximumMemoryBytes: 16 << 20,
		MaximumDuration: 5 * time.Minute, AllowPrivate: privateAllowed,
	}}, map[string]ProjectTaskAdapter{"ventusample": adapter}, payloads, approval, 2)
	if err != nil {
		t.Fatal(err)
	}
	return router, payloads, approval, adapter, envelope
}

func TestProjectTaskRouterRequiresRegisteredRouteAndLocalPayload(t *testing.T) {
	router, payloads, _, adapter, envelope := newProjectRouterFixture(t, "public", false)
	bad := envelope
	bad.TargetProject = "unknown"
	if _, err := router.Dispatch(context.Background(), bad); err == nil {
		t.Fatal("unregistered target project was accepted")
	}
	bad = envelope
	bad.PayloadRef = "https://remote.example/audio.wav"
	if _, err := router.Dispatch(context.Background(), bad); err == nil {
		t.Fatal("remote payload URL was accepted")
	}
	bad = envelope
	bad.PayloadRef = "local://assets/../secrets/token"
	if _, err := router.Dispatch(context.Background(), bad); err == nil {
		t.Fatal("traversal reference was accepted")
	}
	if payloads.calls != 0 || adapter.calls != 0 {
		t.Fatal("invalid handoff reached payload store or target adapter")
	}
}

func TestProjectTaskRouterRequiresApprovalForPrivateData(t *testing.T) {
	_, err := NewProjectTaskRouter([]ProjectHandoffPolicy{{
		SourceProject: "sam", TargetProject: "ventusample", Capability: "music.analysis", Tasks: []string{"analyze_audio"},
		Modalities: []string{"audio"}, MaximumInputBytes: 1024, MaximumOutputBytes: 1024,
		MaximumMemoryBytes: 1 << 20, MaximumDuration: time.Minute, AllowPrivate: true,
	}}, map[string]ProjectTaskAdapter{"ventusample": &fixtureProjectAdapter{}},
		&fixtureProjectPayloadVerifier{}, nil, 1)
	if err == nil {
		t.Fatal("private route was registered without an approval verifier")
	}
	router, _, approval, adapter, envelope := newProjectRouterFixture(t, "private", true)
	if _, err := router.Dispatch(context.Background(), envelope); err == nil {
		t.Fatal("private handoff without an approval receipt was accepted")
	}
	envelope.ApprovalRef = "approval:handoff"
	result, err := router.Dispatch(context.Background(), envelope)
	if err != nil {
		t.Fatal(err)
	}
	if result.Status != "completed" || approval.calls != 1 || adapter.calls != 1 {
		t.Fatalf("private handoff did not pass the approval gate: result=%+v", result)
	}
}

func TestProjectTaskRouterEnforcesPairAndBudgetPolicy(t *testing.T) {
	router, _, _, adapter, envelope := newProjectRouterFixture(t, "public", false)
	bad := envelope
	bad.Capability = "firmware.write"
	if _, err := router.Dispatch(context.Background(), bad); err == nil {
		t.Fatal("unregistered capability was accepted")
	}
	bad = envelope
	bad.PayloadBytes = 1 << 22
	if _, err := router.Dispatch(context.Background(), bad); err == nil {
		t.Fatal("payload above the route budget was accepted")
	}
	bad = envelope
	bad.Modality = "video"
	if _, err := router.Dispatch(context.Background(), bad); err == nil {
		t.Fatal("unregistered modality was accepted")
	}
	if adapter.calls != 0 {
		t.Fatal("policy-invalid handoff reached target adapter")
	}
}

func TestProjectTaskRouterValidatesResultAndCachesCompletedTask(t *testing.T) {
	router, _, _, adapter, envelope := newProjectRouterFixture(t, "public", false)
	first, err := router.Dispatch(context.Background(), envelope)
	if err != nil {
		t.Fatal(err)
	}
	second, err := router.Dispatch(context.Background(), envelope)
	if err != nil {
		t.Fatal(err)
	}
	if first.OutputSHA256 != second.OutputSHA256 || adapter.calls != 1 {
		t.Fatal("completed handoff was executed more than once")
	}
	changedEnvelope := envelope
	changedEnvelope.PayloadSHA256 = strings.Repeat("c", 64)
	if _, err := router.Dispatch(context.Background(), changedEnvelope); err == nil {
		t.Fatal("same task ID was replayed with a different payload digest")
	}

	other, _, _, badAdapter, badEnvelope := newProjectRouterFixture(t, "public", false)
	badAdapter.result.InputSHA256 = strings.Repeat("c", 64)
	if _, err := other.Dispatch(context.Background(), badEnvelope); err == nil {
		t.Fatal("target result with a mismatched input digest was accepted")
	}
}

func TestProjectTaskRouterRejectsUntrustedResultReferences(t *testing.T) {
	router, _, _, adapter, envelope := newProjectRouterFixture(t, "public", false)
	adapter.result.OutputRef = "https://remote.example/result.json"
	if _, err := router.Dispatch(context.Background(), envelope); err == nil {
		t.Fatal("remote result reference was accepted")
	}
}


func TestDefaultEcosystemHandoffCatalogCoversSpecialistsWithoutGrantingPrivateData(t *testing.T) {
	policies := DefaultEcosystemHandoffPolicies()
	if len(policies) < 10 {
		t.Fatalf("specialist route catalog is incomplete: got %d routes", len(policies))
	}
	seen := make(map[string]struct{}, len(policies))
	targets := make(map[string]struct{})
	for _, policy := range policies {
		key := handoffPolicyKey(policy.SourceProject, policy.TargetProject, policy.Capability)
		if _, exists := seen[key]; exists {
			t.Fatalf("duplicate specialist route %q", key)
		}
		seen[key] = struct{}{}
		targets[policy.TargetProject] = struct{}{}
		if policy.AllowPrivate {
			t.Fatalf("default route %q unexpectedly grants private data", key)
		}
		if len(policy.Tasks) == 0 || len(policy.Modalities) == 0 {
			t.Fatalf("route %q is missing task or modality constraints", key)
		}
	}
	for _, target := range []string{"dak", "reaper", "pytyliki", "ventusample", "dind", "oplague", "kaskad", "kungen", "potreby"} {
		if _, ok := targets[target]; !ok {
			t.Fatalf("specialist %q is missing from the handoff catalog", target)
		}
	}
}
