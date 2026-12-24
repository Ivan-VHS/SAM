package main

import (
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"errors"
	"fmt"
	"regexp"
	"sort"
	"strings"
	"sync"
	"time"
)

var (
	ErrAgentInvalidSpec         = errors.New("agent task specification is invalid")
	ErrAgentIdempotencyConflict = errors.New("agent idempotency key was reused for a different task")
	ErrAgentUnknownDependency   = errors.New("agent task dependency does not exist")
	ErrAgentCapacityExceeded    = errors.New("agent task ledger capacity exceeded")
	ErrAgentNoReadyTask         = errors.New("no agent task is ready for this worker")
	ErrAgentInvalidLease        = errors.New("agent task lease is invalid or no longer active")
	ErrAgentLeaseExpired        = errors.New("agent task lease expired")
	ErrAgentBudgetExceeded      = errors.New("agent task exceeded its declared resource budget")
)

type AgentTaskState string

const (
	AgentTaskQueued    AgentTaskState = "queued"
	AgentTaskRunning   AgentTaskState = "running"
	AgentTaskSucceeded AgentTaskState = "succeeded"
	AgentTaskFailed    AgentTaskState = "failed"
)

var (
	agentTaskIDPattern   = regexp.MustCompile(`^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$`)
	agentTaskKeyPattern  = regexp.MustCompile(`^[A-Za-z0-9][A-Za-z0-9._:-]{0,127}$`)
	agentTaskKindPattern = regexp.MustCompile(`^[a-z][a-z0-9_.-]{0,63}$`)
	agentTaskCapPattern  = regexp.MustCompile(`^[a-z][a-z0-9]*(?:[._-][a-z0-9]+)*$`)
	agentTaskSHA256      = regexp.MustCompile(`^[a-f0-9]{64}$`)
)

const (
	maxAgentTaskCount       = 10000
	maxAgentTaskCapabilities = 32
	maxAgentTaskDependencies = 32
	maxAgentTaskAttempts     = 10
	maxAgentLeaseDuration    = 15 * time.Minute
	maxAgentTaskMemoryBytes  = uint64(1 << 30)
)

type AgentTaskSpec struct {
	ID                   string
	IdempotencyKey       string
	Kind                 string
	RequiredCapabilities []string
	Dependencies         []string
	InputSHA256          string
	MaxSteps             uint64
	MaxMemoryBytes       uint64
	MaxAttempts          int
	Deadline             time.Time
}

type AgentTaskSnapshot struct {
	ID                   string
	Kind                 string
	State                AgentTaskState
	Sequence             uint64
	Attempts             int
	RequiredCapabilities []string
	Dependencies         []string
	InputSHA256          string
	MaxSteps             uint64
	MaxMemoryBytes       uint64
	Deadline             time.Time
	Reason               string
}

type AgentTaskLease struct {
	TaskID         string
	LeaseID        uint64
	WorkerID       string
	Deadline       time.Time
	Attempt        int
	MaxSteps       uint64
	MaxMemoryBytes uint64
}

type AgentTaskReceipt struct {
	Sequence       uint64        `json:"sequence"`
	TaskID         string        `json:"task_id"`
	State          AgentTaskState `json:"state"`
	WorkerID       string        `json:"worker_id,omitempty"`
	Attempt        int           `json:"attempt"`
	InputSHA256    string        `json:"input_sha256"`
	ResultSHA256   string        `json:"result_sha256,omitempty"`
	ConsumedSteps  uint64        `json:"consumed_steps"`
	PeakMemory     uint64        `json:"peak_memory_bytes"`
	Reason         string        `json:"reason,omitempty"`
	ObservedAtUTC  time.Time     `json:"observed_at_utc"`
	PreviousSHA256 string        `json:"previous_sha256"`
	EventSHA256    string        `json:"event_sha256"`
}

type agentTaskRecord struct {
	spec       AgentTaskSpec
	specSHA256 string
	state      AgentTaskState
	sequence   uint64
	attempts   int
	lease      AgentTaskLease
	reason     string
}

type AgentTaskLedger struct {
	mu              sync.Mutex
	maxTasks        int
	nextSequence    uint64
	nextLeaseID     uint64
	records         map[string]*agentTaskRecord
	idempotency     map[string]string
	receipts        []AgentTaskReceipt
	receiptHead     string
}

// NewAgentTaskLedger creates a bounded, in-memory queue. Persistence and worker
// execution remain owned by the host; this type only governs admission and state.
func NewAgentTaskLedger(maxTasks int) *AgentTaskLedger {
	if maxTasks < 1 {
		maxTasks = 1
	}
	if maxTasks > maxAgentTaskCount {
		maxTasks = maxAgentTaskCount
	}
	return &AgentTaskLedger{
		maxTasks:    maxTasks,
		records:     make(map[string]*agentTaskRecord, maxTasks),
		idempotency: make(map[string]string, maxTasks),
		receiptHead: strings.Repeat("0", 64),
	}
}

func normalizeAgentTaskSpec(spec AgentTaskSpec, now time.Time) (AgentTaskSpec, string, error) {
	spec.ID = strings.TrimSpace(spec.ID)
	spec.IdempotencyKey = strings.TrimSpace(spec.IdempotencyKey)
	spec.Kind = strings.TrimSpace(spec.Kind)
	if !agentTaskIDPattern.MatchString(spec.ID) ||
		!agentTaskKeyPattern.MatchString(spec.IdempotencyKey) ||
		!agentTaskKindPattern.MatchString(spec.Kind) ||
		!agentTaskSHA256.MatchString(spec.InputSHA256) ||
		spec.MaxSteps == 0 || spec.MaxMemoryBytes == 0 ||
		spec.MaxMemoryBytes > maxAgentTaskMemoryBytes ||
		spec.MaxAttempts < 1 || spec.MaxAttempts > maxAgentTaskAttempts ||
		spec.Deadline.IsZero() || !spec.Deadline.After(now) {
		return AgentTaskSpec{}, "", ErrAgentInvalidSpec
	}
	spec.Deadline = spec.Deadline.UTC()
	if len(spec.RequiredCapabilities) == 0 || len(spec.RequiredCapabilities) > maxAgentTaskCapabilities ||
		len(spec.Dependencies) > maxAgentTaskDependencies {
		return AgentTaskSpec{}, "", ErrAgentInvalidSpec
	}

	spec.RequiredCapabilities = append([]string(nil), spec.RequiredCapabilities...)
	sort.Strings(spec.RequiredCapabilities)
	for i, capability := range spec.RequiredCapabilities {
		capability = strings.TrimSpace(capability)
		if !agentTaskCapPattern.MatchString(capability) || capability == "*" {
			return AgentTaskSpec{}, "", ErrAgentInvalidSpec
		}
		if i > 0 && capability == spec.RequiredCapabilities[i-1] {
			return AgentTaskSpec{}, "", ErrAgentInvalidSpec
		}
		spec.RequiredCapabilities[i] = capability
	}

	spec.Dependencies = append([]string(nil), spec.Dependencies...)
	sort.Strings(spec.Dependencies)
	for i, dependency := range spec.Dependencies {
		if !agentTaskIDPattern.MatchString(dependency) || dependency == spec.ID ||
			(i > 0 && dependency == spec.Dependencies[i-1]) {
			return AgentTaskSpec{}, "", ErrAgentInvalidSpec
		}
	}

	encoded, err := json.Marshal(spec)
	if err != nil {
		return AgentTaskSpec{}, "", fmt.Errorf("%w: encode normalized task: %v", ErrAgentInvalidSpec, err)
	}
	sum := sha256.Sum256(encoded)
	return spec, hex.EncodeToString(sum[:]), nil
}

// Submit is idempotent for an identical normalized payload. Reusing a key for
// different work is a hard conflict, never a silent task replacement.
func (ledger *AgentTaskLedger) Submit(spec AgentTaskSpec, now time.Time) (AgentTaskSnapshot, error) {
	if ledger == nil || now.IsZero() {
		return AgentTaskSnapshot{}, ErrAgentInvalidSpec
	}
	normalized, digest, err := normalizeAgentTaskSpec(spec, now)
	if err != nil {
		return AgentTaskSnapshot{}, err
	}

	ledger.mu.Lock()
	defer ledger.mu.Unlock()

	if existingID, exists := ledger.idempotency[normalized.IdempotencyKey]; exists {
		existing := ledger.records[existingID]
		if existing == nil || existing.specSHA256 != digest {
			return AgentTaskSnapshot{}, ErrAgentIdempotencyConflict
		}
		return snapshotAgentTask(existing), nil
	}
	if _, exists := ledger.records[normalized.ID]; exists {
		return AgentTaskSnapshot{}, ErrAgentInvalidSpec
	}
	if len(ledger.records) >= ledger.maxTasks {
		return AgentTaskSnapshot{}, ErrAgentCapacityExceeded
	}
	for _, dependency := range normalized.Dependencies {
		if _, exists := ledger.records[dependency]; !exists {
			return AgentTaskSnapshot{}, ErrAgentUnknownDependency
		}
	}

	ledger.nextSequence++
	record := &agentTaskRecord{
		spec: normalized, specSHA256: digest, state: AgentTaskQueued,
		sequence: ledger.nextSequence,
	}
	ledger.records[normalized.ID] = record
	ledger.idempotency[normalized.IdempotencyKey] = normalized.ID
	return snapshotAgentTask(record), nil
}

func normalizeAgentCapabilities(capabilities []string) (map[string]struct{}, error) {
	if len(capabilities) > maxAgentTaskCapabilities {
		return nil, ErrAgentInvalidSpec
	}
	result := make(map[string]struct{}, len(capabilities))
	for _, capability := range capabilities {
		capability = strings.TrimSpace(capability)
		if !agentTaskCapPattern.MatchString(capability) || capability == "*" {
			return nil, ErrAgentInvalidSpec
		}
		result[capability] = struct{}{}
	}
	return result, nil
}

func dependenciesReady(ledger *AgentTaskLedger, record *agentTaskRecord) (bool, bool) {
	for _, dependency := range record.spec.Dependencies {
		parent := ledger.records[dependency]
		if parent == nil || parent.state == AgentTaskFailed {
			return false, true
		}
		if parent.state != AgentTaskSucceeded {
			return false, false
		}
	}
	return true, false
}

func (ledger *AgentTaskLedger) expireLease(record *agentTaskRecord, now time.Time) {
	record.lease = AgentTaskLease{}
	if record.attempts >= record.spec.MaxAttempts || !now.Before(record.spec.Deadline) {
		record.state = AgentTaskFailed
		record.reason = "worker lease expired; retry limit or task deadline reached"
		ledger.appendAgentReceipt(record, "", "", 0, 0, record.reason, now)
		return
	}
	record.state = AgentTaskQueued
	record.reason = "worker lease expired; task returned to queue"
	ledger.appendAgentReceipt(record, "", "", 0, 0, record.reason, now)
}

// ClaimReady returns the oldest eligible task. A worker must possess every
// requested capability, and the task's dependencies must already be complete.
func (ledger *AgentTaskLedger) ClaimReady(workerID string, capabilities []string, now time.Time, leaseDuration time.Duration) (AgentTaskLease, error) {
	if ledger == nil || !agentTaskIDPattern.MatchString(strings.TrimSpace(workerID)) ||
		now.IsZero() || leaseDuration <= 0 || leaseDuration > maxAgentLeaseDuration ||
		now.Add(leaseDuration).Before(now) {
		return AgentTaskLease{}, ErrAgentInvalidSpec
	}
	workerCaps, err := normalizeAgentCapabilities(capabilities)
	if err != nil {
		return AgentTaskLease{}, err
	}

	ledger.mu.Lock()
	defer ledger.mu.Unlock()

	var selected *agentTaskRecord
	for _, record := range ledger.records {
		if record.state == AgentTaskRunning && !now.Before(record.lease.Deadline) {
			ledger.expireLease(record, now)
		}
		if record.state != AgentTaskQueued {
			continue
		}
		if !now.Before(record.spec.Deadline) {
			record.state = AgentTaskFailed
			record.reason = "task deadline expired before dispatch"
			ledger.appendAgentReceipt(record, "", "", 0, 0, record.reason, now)
			continue
		}
		ready, dependencyFailed := dependenciesReady(ledger, record)
		if dependencyFailed {
			record.state = AgentTaskFailed
			record.reason = "a required dependency did not succeed"
			ledger.appendAgentReceipt(record, "", "", 0, 0, record.reason, now)
			continue
		}
		if !ready {
			continue
		}
		hasAllCapabilities := true
		for _, required := range record.spec.RequiredCapabilities {
			if _, ok := workerCaps[required]; !ok {
				hasAllCapabilities = false
				break
			}
		}
		if !hasAllCapabilities {
			continue
		}
		if selected == nil || record.sequence < selected.sequence {
			selected = record
		}
	}
	if selected == nil {
		return AgentTaskLease{}, ErrAgentNoReadyTask
	}

	ledger.nextLeaseID++
	if ledger.nextLeaseID == 0 {
		ledger.nextLeaseID++
	}
	selected.attempts++
	selected.state = AgentTaskRunning
	selected.reason = ""
	selected.lease = AgentTaskLease{
		TaskID: selected.spec.ID, LeaseID: ledger.nextLeaseID, WorkerID: strings.TrimSpace(workerID),
		Deadline: now.Add(leaseDuration), Attempt: selected.attempts,
		MaxSteps: selected.spec.MaxSteps, MaxMemoryBytes: selected.spec.MaxMemoryBytes,
	}
	return selected.lease, nil
}

func (ledger *AgentTaskLedger) validateAgentLease(lease AgentTaskLease) (*agentTaskRecord, error) {
	if ledger == nil || lease.TaskID == "" || lease.LeaseID == 0 || lease.WorkerID == "" {
		return nil, ErrAgentInvalidLease
	}
	record := ledger.records[lease.TaskID]
	if record == nil || record.state != AgentTaskRunning ||
		record.lease.LeaseID != lease.LeaseID || record.lease.WorkerID != lease.WorkerID ||
		!record.lease.Deadline.Equal(lease.Deadline) {
		return nil, ErrAgentInvalidLease
	}
	return record, nil
}

func (ledger *AgentTaskLedger) Complete(lease AgentTaskLease, resultSHA256 string, stepsUsed, peakMemoryBytes uint64, now time.Time) (AgentTaskReceipt, error) {
	if !agentTaskSHA256.MatchString(resultSHA256) || now.IsZero() {
		return AgentTaskReceipt{}, ErrAgentInvalidSpec
	}
	ledger.mu.Lock()
	defer ledger.mu.Unlock()

	record, err := ledger.validateAgentLease(lease)
	if err != nil {
		return AgentTaskReceipt{}, err
	}
	if !now.Before(record.lease.Deadline) || !now.Before(record.spec.Deadline) {
		ledger.expireLease(record, now)
		return AgentTaskReceipt{}, ErrAgentLeaseExpired
	}
	if stepsUsed > record.spec.MaxSteps || peakMemoryBytes > record.spec.MaxMemoryBytes {
		record.state = AgentTaskFailed
		record.reason = "worker reported usage above the task's declared budget"
		record.lease = AgentTaskLease{}
		receipt := ledger.appendAgentReceipt(record, lease.WorkerID, resultSHA256, stepsUsed, peakMemoryBytes, record.reason, now)
		return receipt, ErrAgentBudgetExceeded
	}
	record.state = AgentTaskSucceeded
	record.reason = ""
	record.lease = AgentTaskLease{}
	return ledger.appendAgentReceipt(record, lease.WorkerID, resultSHA256, stepsUsed, peakMemoryBytes, "", now), nil
}

func (ledger *AgentTaskLedger) Fail(lease AgentTaskLease, reason string, now time.Time) (AgentTaskReceipt, error) {
	reason = strings.TrimSpace(reason)
	if reason == "" || len(reason) > 512 || now.IsZero() {
		return AgentTaskReceipt{}, ErrAgentInvalidSpec
	}
	ledger.mu.Lock()
	defer ledger.mu.Unlock()

	record, err := ledger.validateAgentLease(lease)
	if err != nil {
		return AgentTaskReceipt{}, err
	}
	if !now.Before(record.lease.Deadline) {
		ledger.expireLease(record, now)
		return AgentTaskReceipt{}, ErrAgentLeaseExpired
	}
	record.state = AgentTaskFailed
	record.reason = reason
	record.lease = AgentTaskLease{}
	return ledger.appendAgentReceipt(record, lease.WorkerID, "", 0, 0, reason, now), nil
}

// Snapshot returns a detached view; callers cannot mutate ledger-owned slices.
func (ledger *AgentTaskLedger) Snapshot(taskID string) (AgentTaskSnapshot, bool) {
	if ledger == nil {
		return AgentTaskSnapshot{}, false
	}
	ledger.mu.Lock()
	defer ledger.mu.Unlock()
	record, exists := ledger.records[taskID]
	if !exists {
		return AgentTaskSnapshot{}, false
	}
	return snapshotAgentTask(record), true
}

func (ledger *AgentTaskLedger) Receipts() []AgentTaskReceipt {
	if ledger == nil {
		return nil
	}
	ledger.mu.Lock()
	defer ledger.mu.Unlock()
	return append([]AgentTaskReceipt(nil), ledger.receipts...)
}

func snapshotAgentTask(record *agentTaskRecord) AgentTaskSnapshot {
	return AgentTaskSnapshot{
		ID: record.spec.ID, Kind: record.spec.Kind, State: record.state,
		Sequence: record.sequence, Attempts: record.attempts,
		RequiredCapabilities: append([]string(nil), record.spec.RequiredCapabilities...),
		Dependencies: append([]string(nil), record.spec.Dependencies...),
		InputSHA256: record.spec.InputSHA256, MaxSteps: record.spec.MaxSteps,
		MaxMemoryBytes: record.spec.MaxMemoryBytes, Deadline: record.spec.Deadline,
		Reason: record.reason,
	}
}

func (ledger *AgentTaskLedger) appendAgentReceipt(record *agentTaskRecord, workerID, resultSHA256 string, stepsUsed, peakMemoryBytes uint64, reason string, now time.Time) AgentTaskReceipt {
	receipt := AgentTaskReceipt{
		Sequence: uint64(len(ledger.receipts) + 1), TaskID: record.spec.ID,
		State: record.state, WorkerID: workerID, Attempt: record.attempts,
		InputSHA256: record.spec.InputSHA256, ResultSHA256: resultSHA256,
		ConsumedSteps: stepsUsed, PeakMemory: peakMemoryBytes, Reason: reason,
		ObservedAtUTC: now.UTC(), PreviousSHA256: ledger.receiptHead,
	}
	payload := receipt
	payload.EventSHA256 = ""
	encoded, _ := json.Marshal(payload)
	digest := sha256.Sum256(encoded)
	receipt.EventSHA256 = hex.EncodeToString(digest[:])
	ledger.receiptHead = receipt.EventSHA256
	ledger.receipts = append(ledger.receipts, receipt)
	return receipt
}
