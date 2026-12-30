package main

import (
	"context"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"errors"
	"fmt"
	"regexp"
	"strings"
	"sync"
	"time"
)

const (
	projectHandoffContract = "ivan-vhs.project-handoff.v1"
	maxProjectIDLength = 64
	maxHandoffBudgetBytes int64 = 1 << 30
	maxHandoffDuration = 30 * time.Minute
)

var projectIDPattern = regexp.MustCompile("^[a-z][a-z0-9-]{0,63}$")
var projectDigestPattern = regexp.MustCompile("^[a-fA-F0-9]{64}$")

type ProjectTaskEnvelope struct {
	Contract        string
	Version         int
	TaskID          string
	RequestID       string
	SourceProject   string
	TargetProject   string
	Capability      string
	Task            string
	Modality        string
	DataClass       string
	PayloadRef      string
	PayloadSHA256   string
	PayloadBytes    int64
	RightsReference string
	ApprovalRef     string
	Deadline        time.Time
	MaximumOutputBytes int64
	MaximumMemoryBytes int64
}

type ProjectTaskResult struct {
	Contract       string
	Version        int
	TaskID         string
	TargetProject  string
	Status         string
	InputSHA256    string
	OutputRef      string
	OutputSHA256   string
	OutputBytes    int64
	EvidenceRefs   []string
	CompletedAt    time.Time
	ErrorCode      string
}

type ProjectHandoffPolicy struct {
	SourceProject string
	TargetProject string
	Capability    string
	Tasks         []string
	Modalities    []string
	MaximumInputBytes int64
	MaximumOutputBytes int64
	MaximumMemoryBytes int64
	MaximumDuration time.Duration
	AllowPrivate bool
}

type ProjectPayloadVerifier interface {
	VerifyLocalPayload(context.Context, string, string, int64) error
}

type ProjectHandoffApprovalVerifier interface {
	VerifyProjectHandoff(context.Context, ProjectTaskEnvelope) error
}

type ProjectTaskAdapter interface {
	ExecuteProjectTask(context.Context, ProjectTaskEnvelope) (ProjectTaskResult, error)
}

type projectTaskCompletion struct {
	Fingerprint string
	Result ProjectTaskResult
	Failure string
}

type projectTaskFlight struct {
	Fingerprint string
	Done chan struct{}
	Result ProjectTaskResult
	Failure string
}

type ProjectTaskRouter struct {
	policies map[string]ProjectHandoffPolicy
	adapters map[string]ProjectTaskAdapter
	payloads ProjectPayloadVerifier
	approvals ProjectHandoffApprovalVerifier
	semaphore chan struct{}
	mu sync.Mutex
	completed map[string]projectTaskCompletion
	inFlight map[string]*projectTaskFlight
}

func handoffPolicyKey(source, target, capability string) string {
	return source + "|" + target + "|" + capability
}

func NewProjectTaskRouter(policies []ProjectHandoffPolicy, adapters map[string]ProjectTaskAdapter,
	payloads ProjectPayloadVerifier, approvals ProjectHandoffApprovalVerifier,
	maximumConcurrency int) (*ProjectTaskRouter, error) {
	if len(policies) == 0 || len(policies) > 128 || payloads == nil {
		return nil, errors.New("project handoff requires policies and a local payload verifier")
	}
	if maximumConcurrency < 1 || maximumConcurrency > 32 {
		return nil, errors.New("handoff concurrency must be in 1..32")
	}
	registered := make(map[string]ProjectHandoffPolicy, len(policies))
	for _, policy := range policies {
		if !projectIDPattern.MatchString(policy.SourceProject) ||
			!projectIDPattern.MatchString(policy.TargetProject) ||
			policy.SourceProject == policy.TargetProject ||
			policy.Capability == "" || len(policy.Capability) > 96 {
			return nil, errors.New("handoff policy contains an invalid project identity or capability")
		}
		if policy.MaximumInputBytes < 1 || policy.MaximumInputBytes > maxHandoffBudgetBytes ||
			policy.MaximumOutputBytes < 1 || policy.MaximumOutputBytes > maxHandoffBudgetBytes ||
			policy.MaximumMemoryBytes < 1<<20 || policy.MaximumMemoryBytes > 512<<20 ||
			policy.MaximumDuration <= 0 || policy.MaximumDuration > maxHandoffDuration {
			return nil, fmt.Errorf("handoff policy %s -> %s has invalid budgets", policy.SourceProject, policy.TargetProject)
		}
		if len(policy.Tasks) == 0 || len(policy.Tasks) > 16 {
			return nil, errors.New("handoff policy must declare one to sixteen tasks")
		}
		seenTasks := make(map[string]struct{}, len(policy.Tasks))
		for _, task := range policy.Tasks {
			if task == "" || len(task) > 96 {
				return nil, errors.New("handoff task name is invalid")
			}
			if _, duplicate := seenTasks[task]; duplicate {
				return nil, errors.New("handoff task names must be unique")
			}
			seenTasks[task] = struct{}{}
		}
		if len(policy.Modalities) == 0 || len(policy.Modalities) > 6 {
			return nil, errors.New("handoff policy must declare one to six modalities")
		}
		seen := make(map[string]struct{}, len(policy.Modalities))
		for _, modality := range policy.Modalities {
			switch modality {
			case "text", "code", "document", "image", "audio", "video", "tensor":
			default:
				return nil, fmt.Errorf("handoff modality %q is unsupported", modality)
			}
			if _, duplicate := seen[modality]; duplicate {
				return nil, errors.New("handoff modalities must be unique")
			}
			seen[modality] = struct{}{}
		}
		key := handoffPolicyKey(policy.SourceProject, policy.TargetProject, policy.Capability)
		if _, exists := registered[key]; exists {
			return nil, errors.New("duplicate project handoff route")
		}
		if adapters[policy.TargetProject] == nil {
			return nil, fmt.Errorf("target project %q has no registered adapter", policy.TargetProject)
		}
		if policy.AllowPrivate && approvals == nil {
			return nil, errors.New("routes that allow private data require an approval verifier")
		}
		policy.Tasks = append([]string(nil), policy.Tasks...)
		policy.Modalities = append([]string(nil), policy.Modalities...)
		registered[key] = policy
	}
	adapterCopy := make(map[string]ProjectTaskAdapter, len(adapters))
	for project, adapter := range adapters {
		if !projectIDPattern.MatchString(project) || adapter == nil {
			return nil, errors.New("project adapter registry contains an invalid entry")
		}
		adapterCopy[project] = adapter
	}
	return &ProjectTaskRouter{
		policies: registered, adapters: adapterCopy, payloads: payloads,
		approvals: approvals, semaphore: make(chan struct{}, maximumConcurrency),
		completed: make(map[string]projectTaskCompletion), inFlight: make(map[string]*projectTaskFlight),
	}, nil
}

func validateProjectTaskEnvelope(envelope ProjectTaskEnvelope, policy ProjectHandoffPolicy, now time.Time) error {
	if envelope.Contract != projectHandoffContract || envelope.Version != 1 {
		return errors.New("unsupported project handoff contract")
	}
	if envelope.TaskID == "" || len(envelope.TaskID) > 128 ||
		envelope.RequestID == "" || len(envelope.RequestID) > 96 {
		return errors.New("handoff task and request identifiers are required")
	}
	if envelope.SourceProject != policy.SourceProject || envelope.TargetProject != policy.TargetProject ||
		envelope.Capability != policy.Capability {
		return errors.New("handoff identity does not match the registered route")
	}
	if envelope.PayloadRef == "" || !strings.HasPrefix(envelope.PayloadRef, "local://") ||
		len(envelope.PayloadRef) > 512 || strings.Contains(envelope.PayloadRef, "..") ||
		strings.ContainsAny(envelope.PayloadRef, " \t\r\n") {
		return errors.New("handoff payload must be an opaque local reference")
	}
	if !projectDigestPattern.MatchString(envelope.PayloadSHA256) {
		return errors.New("handoff payload SHA-256 is invalid")
	}
	if envelope.PayloadBytes < 1 || envelope.PayloadBytes > policy.MaximumInputBytes {
		return errors.New("handoff payload exceeds the route input budget")
	}
	if strings.TrimSpace(envelope.RightsReference) == "" || len(envelope.RightsReference) > 512 {
		return errors.New("handoff rights reference is required")
	}
	if envelope.DataClass != "public" && envelope.DataClass != "internal" &&
		envelope.DataClass != "private" && envelope.DataClass != "restricted" {
		return errors.New("handoff data classification is invalid")
	}
	if (envelope.DataClass == "private" || envelope.DataClass == "restricted") &&
		(!policy.AllowPrivate || strings.TrimSpace(envelope.ApprovalRef) == "") {
		return errors.New("private or restricted handoff requires an explicitly approved route")
	}
	if envelope.DataClass == "restricted" && envelope.TargetProject != "dak" && envelope.TargetProject != "sam" {
		return errors.New("restricted payloads may only enter the DAK or SAM local host boundary")
	}
	if !containsString(policy.Modalities, envelope.Modality) {
		return errors.New("handoff modality is not supported by the target route")
	}
	if !containsString(policy.Tasks, envelope.Task) {
		return errors.New("handoff task is not registered for the target capability")
	}
	if envelope.Deadline.IsZero() || !envelope.Deadline.After(now) ||
		envelope.Deadline.Sub(now) > policy.MaximumDuration {
		return errors.New("handoff deadline is outside the route duration budget")
	}
	if envelope.MaximumOutputBytes < 1 || envelope.MaximumOutputBytes > policy.MaximumOutputBytes ||
		envelope.MaximumMemoryBytes < 1<<20 || envelope.MaximumMemoryBytes > policy.MaximumMemoryBytes {
		return errors.New("handoff output or memory budget exceeds the route policy")
	}
	return nil
}

func validateProjectTaskResult(envelope ProjectTaskEnvelope, result ProjectTaskResult) error {
	if result.Contract != projectHandoffContract || result.Version != 1 ||
		result.TaskID != envelope.TaskID || result.TargetProject != envelope.TargetProject {
		return errors.New("handoff result identity does not match the request")
	}
	if result.Status != "completed" {
		return fmt.Errorf("target project did not complete the task: %s", result.Status)
	}
	if !strings.EqualFold(result.InputSHA256, envelope.PayloadSHA256) {
		return errors.New("handoff result input digest does not match the request")
	}
	if !strings.HasPrefix(result.OutputRef, "local://") || strings.Contains(result.OutputRef, "..") ||
		len(result.OutputRef) > 512 || !projectDigestPattern.MatchString(result.OutputSHA256) {
		return errors.New("handoff result output reference or digest is invalid")
	}
	if result.OutputBytes < 0 || result.OutputBytes > envelope.MaximumOutputBytes ||
		result.CompletedAt.IsZero() || result.CompletedAt.After(envelope.Deadline) {
		return errors.New("handoff result exceeds its output or deadline budget")
	}
	if len(result.EvidenceRefs) > 64 {
		return errors.New("handoff result contains too many evidence references")
	}
	for _, reference := range result.EvidenceRefs {
		if !strings.HasPrefix(reference, "local://") && !strings.HasPrefix(reference, "repo:") {
			return errors.New("handoff evidence reference is not a local or repository reference")
		}
	}
	return nil
}

// Dispatch transfers only an opaque local payload reference. The host verifies
// its bytes and rights; the target adapter returns a digest-bound result.
func (router *ProjectTaskRouter) Dispatch(ctx context.Context, envelope ProjectTaskEnvelope) (ProjectTaskResult, error) {
	if router == nil || ctx == nil {
		return ProjectTaskResult{}, errors.New("project task router and context are required")
	}
	key := handoffPolicyKey(envelope.SourceProject, envelope.TargetProject, envelope.Capability)
	policy, ok := router.policies[key]
	if !ok {
		return ProjectTaskResult{}, errors.New("project handoff route is not registered")
	}
	if err := validateProjectTaskEnvelope(envelope, policy, time.Now().UTC()); err != nil {
		return ProjectTaskResult{}, err
	}
	if envelope.DataClass == "private" || envelope.DataClass == "restricted" {
		if router.approvals == nil {
			return ProjectTaskResult{}, errors.New("handoff approval verifier is not configured")
		}
		if err := router.approvals.VerifyProjectHandoff(ctx, envelope); err != nil {
			return ProjectTaskResult{}, fmt.Errorf("handoff approval verification failed: %w", err)
		}
	}
	if err := router.payloads.VerifyLocalPayload(ctx, envelope.PayloadRef, envelope.PayloadSHA256, envelope.PayloadBytes); err != nil {
		return ProjectTaskResult{}, fmt.Errorf("handoff payload verification failed: %w", err)
	}
	encoded, err := json.Marshal(envelope)
	if err != nil {
		return ProjectTaskResult{}, fmt.Errorf("encode handoff identity: %w", err)
	}
	fingerprintBytes := sha256.Sum256(encoded)
	fingerprint := hex.EncodeToString(fingerprintBytes[:])
	cacheKey := envelope.SourceProject + ":" + envelope.TaskID

	router.mu.Lock()
	if previous, exists := router.completed[cacheKey]; exists {
		router.mu.Unlock()
		if previous.Fingerprint != fingerprint {
			return ProjectTaskResult{}, errors.New("task ID was already used with a different handoff envelope")
		}
		if previous.Failure != "" {
			return previous.Result, fmt.Errorf("handoff was already finalized: %s", previous.Failure)
		}
		return previous.Result, nil
	}
	if flight, exists := router.inFlight[cacheKey]; exists {
		if flight.Fingerprint != fingerprint {
			router.mu.Unlock()
			return ProjectTaskResult{}, errors.New("in-flight task ID was reused with a different handoff envelope")
		}
		router.mu.Unlock()
		select {
		case <-ctx.Done():
			return ProjectTaskResult{}, ctx.Err()
		case <-flight.Done:
			if flight.Failure != "" {
				return flight.Result, fmt.Errorf("concurrent handoff was finalized: %s", flight.Failure)
			}
			return flight.Result, nil
		}
	}
	if len(router.completed) >= 10_000 {
		router.mu.Unlock()
		return ProjectTaskResult{}, errors.New("project handoff receipt capacity reached")
	}
	flight := &projectTaskFlight{Fingerprint: fingerprint, Done: make(chan struct{})}
	router.inFlight[cacheKey] = flight
	router.mu.Unlock()

	finish := func(result ProjectTaskResult, failure string) (ProjectTaskResult, error) {
		if result.TaskID == "" {
			result = ProjectTaskResult{
				Contract: projectHandoffContract, Version: 1,
				TaskID: envelope.TaskID, TargetProject: envelope.TargetProject,
				Status: "failed", InputSHA256: envelope.PayloadSHA256,
				CompletedAt: time.Now().UTC(), ErrorCode: "handoff-failed",
			}
		}
		router.mu.Lock()
		flight.Result = result
		flight.Failure = failure
		router.completed[cacheKey] = projectTaskCompletion{
			Fingerprint: fingerprint, Result: result, Failure: failure,
		}
		delete(router.inFlight, cacheKey)
		close(flight.Done)
		router.mu.Unlock()
		if failure != "" {
			return result, errors.New(failure)
		}
		return result, nil
	}

	deadline := time.Until(envelope.Deadline)
	callCtx, cancel := context.WithTimeout(ctx, deadline)
	defer cancel()
	select {
	case router.semaphore <- struct{}{}:
		defer func() { <-router.semaphore }()
	case <-callCtx.Done():
		return finish(ProjectTaskResult{}, "handoff deadline or caller context expired: "+callCtx.Err().Error())
	}
	adapter := router.adapters[envelope.TargetProject]
	result, err := adapter.ExecuteProjectTask(callCtx, envelope)
	if err != nil {
		return finish(ProjectTaskResult{}, fmt.Sprintf("target project %s failed: %v", envelope.TargetProject, err))
	}
	if err := validateProjectTaskResult(envelope, result); err != nil {
		return finish(ProjectTaskResult{}, "target result validation failed: "+err.Error())
	}
	return finish(result, "")
}

func projectPayloadDigest(value []byte) string {
	digest := sha256.Sum256(value)
	return hex.EncodeToString(digest[:])
}
