package main

import (
	"fmt"
	"errors"
	"regexp"
	"strings"
	"sort"
	"sync"
	"time"
)

const maxMemoryRecords = 10_000

var sha256Pattern = regexp.MustCompile(`^[a-f0-9]{64}$`)

type MemoryScope string

const (
	MemoryScopeSession MemoryScope = "session"
	MemoryScopeProject MemoryScope = "project"
	MemoryScopeProfile MemoryScope = "profile"
)

type MemoryRecord struct {
	ID            string
	Scope         MemoryScope
	Category      string
	PayloadRef    string // opaque local:// handle; payload bytes are never stored here
	ContentSHA256 string
	SourceRef     string
	SourceSHA256  string
	ConsentRef    string
	Purpose       string
	CreatedAt     time.Time
	ExpiresAt     time.Time
}

type MemoryTombstone struct {
	MemoryID           string
	Actor              string
	Reason             string
	CreatedAt          time.Time
	PhysicalDeleteState string
	CompletedAt        time.Time
}

type MemoryDeletionRequest struct {
	MemoryID   string
	PayloadRef string
	Digest     string
	RequestedAt time.Time
	Reason     string
}

// MemoryConsentVerifier is implemented only by a trusted local host adapter.
// The ledger never treats a client-supplied boolean as proof of consent.
type MemoryConsentVerifier interface {
	VerifyMemoryConsent(record MemoryRecord) error
}

type MemoryLedger struct {
	mu         sync.RWMutex
	records    map[string]MemoryRecord
	tombstones map[string]MemoryTombstone
}

func NewMemoryLedger() *MemoryLedger {
	return &MemoryLedger{
		records: make(map[string]MemoryRecord),
		tombstones: make(map[string]MemoryTombstone),
	}
}

func (ledger *MemoryLedger) Store(record MemoryRecord, verifier MemoryConsentVerifier) error {
	if ledger == nil {
		return errors.New("memory ledger is nil")
	}
	ledger.mu.Lock()
	defer ledger.mu.Unlock()
	if verifier == nil {
		return errors.New("trusted memory consent verifier is required")
	}
	if record.ID == "" || len(record.ID) > 96 ||
		len(record.ConsentRef) < 3 || len(record.ConsentRef) > 256 ||
		len(record.Purpose) < 3 || len(record.Purpose) > 512 ||
		len(record.SourceRef) < 1 || len(record.SourceRef) > 1024 ||
		record.PayloadRef == "" || len(record.PayloadRef) > 512 {
		return errors.New("memory identity, source, payload handle, purpose or consent reference is outside its contract")
	}
	if record.Scope != MemoryScopeSession && record.Scope != MemoryScopeProject && record.Scope != MemoryScopeProfile {
		return errors.New("unsupported memory scope")
	}
	if record.Category != "preference" && record.Category != "project_context" &&
		record.Category != "episodic" && record.Category != "semantic" {
		return errors.New("unsupported memory category")
	}
	if !strings.HasPrefix(record.PayloadRef, "local://") || strings.Contains(record.PayloadRef, "..") {
		return errors.New("memory payload must be an opaque traversal-free local handle")
	}
	if !sha256Pattern.MatchString(record.ContentSHA256) || !sha256Pattern.MatchString(record.SourceSHA256) {
		return errors.New("content and source SHA-256 digests are required")
	}
	if record.CreatedAt.IsZero() || record.ExpiresAt.IsZero() || !record.ExpiresAt.After(record.CreatedAt) {
		return errors.New("memory creation and expiry timestamps are invalid")
	}
	if record.ExpiresAt.Sub(record.CreatedAt) > 365*24*time.Hour {
		return errors.New("memory retention exceeds the one-year ceiling")
	}
	if len(ledger.records)+len(ledger.tombstones) >= maxMemoryRecords {
		return errors.New("memory ledger record ceiling reached")
	}
	if _, exists := ledger.records[record.ID]; exists {
		return errors.New("memory identifier already exists")
	}
	if _, revoked := ledger.tombstones[record.ID]; revoked {
		return errors.New("revoked memory identifiers cannot be reused")
	}
	if err := verifier.VerifyMemoryConsent(record); err != nil {
		return fmt.Errorf("memory consent verification failed: %w", err)
	}
	ledger.records[record.ID] = record
	return nil
}

func (ledger *MemoryLedger) Get(id string, now time.Time) (MemoryRecord, error) {
	if ledger == nil {
		return MemoryRecord{}, errors.New("memory ledger is nil")
	}
	ledger.mu.RLock()
	defer ledger.mu.RUnlock()
	if _, revoked := ledger.tombstones[id]; revoked {
		return MemoryRecord{}, errors.New("memory was revoked")
	}
	record, ok := ledger.records[id]
	if !ok {
		return MemoryRecord{}, errors.New("memory not found")
	}
	if now.IsZero() || !now.Before(record.ExpiresAt) {
		return MemoryRecord{}, errors.New("memory has expired; explicit expiry processing is required")
	}
	return record, nil
}

// Expire records a terminal retention event and returns a deletion request for
// the trusted local payload adapter. It never claims that physical erasure has
// completed; callers must acknowledge that operation separately.
func (ledger *MemoryLedger) Expire(id, actor string, now time.Time) (MemoryDeletionRequest, error) {
	if ledger == nil || actor == "" || len(actor) > 256 || now.IsZero() {
		return MemoryDeletionRequest{}, errors.New("ledger, bounded actor and timestamp are required")
	}
	ledger.mu.Lock()
	defer ledger.mu.Unlock()
	record, ok := ledger.records[id]
	if !ok {
		if _, expired := ledger.tombstones[id]; expired {
			return MemoryDeletionRequest{}, errors.New("memory was already finalized")
		}
		return MemoryDeletionRequest{}, errors.New("memory not found")
	}
	if now.Before(record.ExpiresAt) {
		return MemoryDeletionRequest{}, errors.New("memory retention has not expired")
	}
	ledger.tombstones[id] = MemoryTombstone{
		MemoryID: id, Actor: actor, Reason: "retention expired", CreatedAt: now,
		PhysicalDeleteState: "requested",
	}
	delete(ledger.records, id)
	return MemoryDeletionRequest{
		MemoryID: id, PayloadRef: record.PayloadRef, Digest: record.ContentSHA256,
		RequestedAt: now, Reason: "retention expired",
	}, nil
}

// Revoke removes the record from the live index and creates an irreversible
// tombstone. Physical payload erasure is delegated to the trusted local store;
// this function returns a deletion request and does not claim that disk bytes
// have already been securely erased.
func (ledger *MemoryLedger) Revoke(id, actor, reason string, now time.Time) (MemoryDeletionRequest, error) {
	if ledger == nil || actor == "" || len(actor) > 256 || reason == "" || len(reason) > 2048 || now.IsZero() {
		return MemoryDeletionRequest{}, errors.New("ledger, bounded actor, reason and timestamp are required")
	}
	ledger.mu.Lock()
	defer ledger.mu.Unlock()
	record, ok := ledger.records[id]
	if !ok {
		if _, revoked := ledger.tombstones[id]; revoked {
			return MemoryDeletionRequest{}, errors.New("memory was already revoked")
		}
		return MemoryDeletionRequest{}, errors.New("memory not found")
	}
	ledger.tombstones[id] = MemoryTombstone{
		MemoryID: id, Actor: actor, Reason: reason, CreatedAt: now,
		PhysicalDeleteState: "requested",
	}
	delete(ledger.records, id)
	return MemoryDeletionRequest{
		MemoryID: id, PayloadRef: record.PayloadRef, Digest: record.ContentSHA256,
		RequestedAt: now, Reason: reason,
	}, nil
}

func (ledger *MemoryLedger) RecordPhysicalDeletion(id string, success bool, completedAt time.Time) error {
	if ledger == nil || completedAt.IsZero() {
		return errors.New("ledger and completion timestamp are required")
	}
	ledger.mu.Lock()
	defer ledger.mu.Unlock()
	tombstone, ok := ledger.tombstones[id]
	if !ok {
		return errors.New("memory tombstone not found")
	}
	if tombstone.PhysicalDeleteState != "requested" {
		return errors.New("physical deletion is already finalized")
	}
	if completedAt.Before(tombstone.CreatedAt) {
		return errors.New("physical deletion completion cannot predate the deletion request")
	}
	tombstone.CompletedAt = completedAt
	if success {
		tombstone.PhysicalDeleteState = "confirmed"
	} else {
		tombstone.PhysicalDeleteState = "failed"
	}
	ledger.tombstones[id] = tombstone
	return nil
}

func (ledger *MemoryLedger) ActiveCount() int {
	if ledger == nil { return 0 }
	ledger.mu.RLock()
	defer ledger.mu.RUnlock()
	return len(ledger.records)
}

func (ledger *MemoryLedger) Tombstone(id string) (MemoryTombstone, bool) {
	if ledger == nil { return MemoryTombstone{}, false }
	ledger.mu.RLock()
	defer ledger.mu.RUnlock()
	value, ok := ledger.tombstones[id]
	return value, ok
}



const memoryLedgerSnapshotSchema = "sam.memory-ledger.v1"

type MemoryLedgerSnapshot struct {
	Schema     string            `json:"schema"`
	Records    []MemoryRecord    `json:"records"`
	Tombstones []MemoryTombstone `json:"tombstones"`
}

// Snapshot produces a deterministic metadata-only export. Payload bytes remain
// in the encrypted local store and are never copied into this ledger.
func (ledger *MemoryLedger) Snapshot() (MemoryLedgerSnapshot, error) {
	if ledger == nil {
		return MemoryLedgerSnapshot{}, errors.New("memory ledger is nil")
	}
	ledger.mu.RLock()
	defer ledger.mu.RUnlock()
	snapshot := MemoryLedgerSnapshot{
		Schema: memoryLedgerSnapshotSchema,
		Records: make([]MemoryRecord, 0, len(ledger.records)),
		Tombstones: make([]MemoryTombstone, 0, len(ledger.tombstones)),
	}
	for _, record := range ledger.records {
		snapshot.Records = append(snapshot.Records, record)
	}
	for _, tombstone := range ledger.tombstones {
		snapshot.Tombstones = append(snapshot.Tombstones, tombstone)
	}
	sort.Slice(snapshot.Records, func(i, j int) bool { return snapshot.Records[i].ID < snapshot.Records[j].ID })
	sort.Slice(snapshot.Tombstones, func(i, j int) bool { return snapshot.Tombstones[i].MemoryID < snapshot.Tombstones[j].MemoryID })
	return snapshot, nil
}

// Restore validates a previously encrypted snapshot through the same trusted
// consent verifier used at admission. Revocation tombstones remain terminal.
func (ledger *MemoryLedger) Restore(snapshot MemoryLedgerSnapshot, verifier MemoryConsentVerifier) error {
	if ledger == nil || verifier == nil || snapshot.Schema != memoryLedgerSnapshotSchema ||
		len(snapshot.Records) > maxMemoryRecords || len(snapshot.Tombstones) > maxMemoryRecords {
		return errors.New("memory snapshot, ledger or trusted consent verifier is invalid")
	}
	candidate := NewMemoryLedger()
	for _, record := range snapshot.Records {
		if err := candidate.Store(record, verifier); err != nil {
			return fmt.Errorf("restore memory %q: %w", record.ID, err)
		}
	}
	for _, tombstone := range snapshot.Tombstones {
		if tombstone.MemoryID == "" || len(tombstone.MemoryID) > 96 ||
			tombstone.Actor == "" || len(tombstone.Actor) > 256 ||
			tombstone.Reason == "" || len(tombstone.Reason) > 2048 ||
			tombstone.CreatedAt.IsZero() {
			return errors.New("memory snapshot contains an invalid tombstone")
		}
		if _, exists := candidate.records[tombstone.MemoryID]; exists {
			return errors.New("memory snapshot contains both a live record and its tombstone")
		}
		if _, exists := candidate.tombstones[tombstone.MemoryID]; exists {
			return errors.New("memory snapshot contains duplicate tombstones")
		}
		switch tombstone.PhysicalDeleteState {
		case "requested":
			if !tombstone.CompletedAt.IsZero() {
				return errors.New("pending physical deletion has a completion timestamp")
			}
		case "confirmed", "failed":
			if tombstone.CompletedAt.IsZero() || tombstone.CompletedAt.Before(tombstone.CreatedAt) {
				return errors.New("finalized physical deletion has an invalid timestamp")
			}
		default:
			return errors.New("memory snapshot contains an unknown deletion state")
		}
		candidate.tombstones[tombstone.MemoryID] = tombstone
	}
	ledger.mu.Lock()
	ledger.records = candidate.records
	ledger.tombstones = candidate.tombstones
	ledger.mu.Unlock()
	return nil
}
