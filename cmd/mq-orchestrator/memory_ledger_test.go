package main

import (
	"errors"
	"strconv"
	"strings"
	"testing"
	"time"
)

type consentVerifierFunc func(MemoryRecord) error

func (verify consentVerifierFunc) VerifyMemoryConsent(record MemoryRecord) error {
	return verify(record)
}

func allowFixtureConsent(record MemoryRecord) error {
	if record.ConsentRef != "consent:project-memory-01" {
		return errors.New("unknown consent receipt")
	}
	return nil
}

func rejectFixtureConsent(MemoryRecord) error {
	return errors.New("consent receipt signature is invalid")
}

func validMemoryRecord() MemoryRecord {
	now := time.Date(2026, 12, 9, 12, 0, 0, 0, time.UTC)
	return MemoryRecord{
		ID: "mem-1", Scope: MemoryScopeProject, Category: "project_context",
		PayloadRef: "local://memory/mem-1", ContentSHA256: strings.Repeat("a", 64),
		SourceRef: "repo:Ivan-VHS/SAM/docs/README.md", SourceSHA256: strings.Repeat("b", 64),
		ConsentRef: "consent:project-memory-01", Purpose: "remember explicit project context",
		CreatedAt: now, ExpiresAt: now.Add(30 * 24 * time.Hour),
	}
}

func TestMemoryLedgerRequiresTrustedConsentAndLocalOpaquePayload(t *testing.T) {
	ledger := NewMemoryLedger()
	record := validMemoryRecord()
	if err := ledger.Store(record, nil); err == nil {
		t.Fatal("missing trusted consent verifier must be rejected")
	}
	if err := ledger.Store(record, consentVerifierFunc(rejectFixtureConsent)); err == nil {
		t.Fatal("invalid consent receipt must be rejected")
	}

	record = validMemoryRecord()
	record.ConsentRef = ""
	if err := ledger.Store(record, consentVerifierFunc(allowFixtureConsent)); err == nil {
		t.Fatal("missing consent reference must be rejected")
	}
	record = validMemoryRecord()
	record.PayloadRef = "https://remote.example/memory"
	if err := ledger.Store(record, consentVerifierFunc(allowFixtureConsent)); err == nil {
		t.Fatal("remote payload must be rejected")
	}
	record = validMemoryRecord()
	record.PayloadRef = "local://memory/../secret"
	if err := ledger.Store(record, consentVerifierFunc(allowFixtureConsent)); err == nil {
		t.Fatal("path traversal must be rejected")
	}
	record = validMemoryRecord()
	record.ExpiresAt = record.CreatedAt.Add(400 * 24 * time.Hour)
	if err := ledger.Store(record, consentVerifierFunc(allowFixtureConsent)); err == nil {
		t.Fatal("retention above one year must be rejected")
	}
}

func TestMemoryLedgerRejectsAdmissionAfterCapacityIsReached(t *testing.T) {
    ledger := NewMemoryLedger()
    verifier := consentVerifierFunc(allowFixtureConsent)
    base := validMemoryRecord()

    for index := 0; index < maxMemoryRecords; index++ {
        record := base
        record.ID = "mem-" + strconv.Itoa(index)
        record.PayloadRef = "local://memory/" + record.ID
        if err := ledger.Store(record, verifier); err != nil {
            t.Fatalf("store record %d: %v", index, err)
        }
    }

    overflow := base
    overflow.ID = "mem-over-capacity"
    overflow.PayloadRef = "local://memory/" + overflow.ID
    if err := ledger.Store(overflow, verifier); err == nil {
        t.Fatal("ledger must reject records after reaching its fixed capacity")
    }
    if ledger.ActiveCount() != maxMemoryRecords {
        t.Fatalf("capacity rejection changed active count: got %d, want %d",
            ledger.ActiveCount(), maxMemoryRecords)
    }
}

func TestMemoryLedgerExpiryAndRevocationAreTerminal(t *testing.T) {
	ledger := NewMemoryLedger()
	record := validMemoryRecord()
	if err := ledger.Store(record, consentVerifierFunc(allowFixtureConsent)); err != nil {
		t.Fatal(err)
	}
	if ledger.ActiveCount() != 1 {
		t.Fatal("expected one active record")
	}

	deleteRequest, err := ledger.Revoke(record.ID, "operator", "user requested deletion", record.CreatedAt.Add(time.Hour))
	if err != nil {
		t.Fatal(err)
	}
	if deleteRequest.PayloadRef != record.PayloadRef || deleteRequest.Digest != record.ContentSHA256 {
		t.Fatal("deletion request must identify the opaque payload and digest")
	}
	if ledger.ActiveCount() != 0 {
		t.Fatal("revoked record must leave the live index")
	}
	if _, err := ledger.Get(record.ID, record.CreatedAt.Add(2*time.Hour)); err == nil {
		t.Fatal("revoked memory must not be readable")
	}
	if err := ledger.Store(record, consentVerifierFunc(allowFixtureConsent)); err == nil {
		t.Fatal("revoked identifiers must not be reused")
	}
	if _, err := ledger.Revoke(record.ID, "operator", "duplicate deletion", record.CreatedAt.Add(2*time.Hour)); err == nil {
		t.Fatal("double revoke must be rejected")
	}
	tombstone, ok := ledger.Tombstone(record.ID)
	if !ok {
		t.Fatal("revocation tombstone is missing")
	}
	if tombstone.PhysicalDeleteState != "requested" || !tombstone.CompletedAt.IsZero() {
		t.Fatal("revocation must remain pending until the local store confirms deletion")
	}
	completedAt := record.CreatedAt.Add(3 * time.Hour)
	if err := ledger.RecordPhysicalDeletion(record.ID, true, record.CreatedAt.Add(-time.Second)); err == nil {
		t.Fatal("physical deletion completion cannot predate the revocation request")
	}
	if err := ledger.RecordPhysicalDeletion(record.ID, true, completedAt); err != nil {
		t.Fatal(err)
	}
	tombstone, _ = ledger.Tombstone(record.ID)
	if tombstone.PhysicalDeleteState != "confirmed" || !tombstone.CompletedAt.Equal(completedAt) {
		t.Fatal("physical deletion receipt was not recorded")
	}
	if err := ledger.RecordPhysicalDeletion(record.ID, true, completedAt.Add(time.Hour)); err == nil {
		t.Fatal("a finalized deletion receipt must not be overwritten")
	}
}

func TestMemoryLedgerExpiryRequiresExplicitDeletionRequest(t *testing.T) {
	ledger := NewMemoryLedger()
	record := validMemoryRecord()
	if err := ledger.Store(record, consentVerifierFunc(allowFixtureConsent)); err != nil {
		t.Fatal(err)
	}
	if _, err := ledger.Get(record.ID, record.ExpiresAt); err == nil {
		t.Fatal("record at exact expiry must be unavailable")
	}
	if ledger.ActiveCount() != 1 {
		t.Fatal("expired metadata must remain until explicit deletion processing")
	}
	if _, err := ledger.Expire(record.ID, "retention-worker", record.ExpiresAt.Add(-time.Second)); err == nil {
		t.Fatal("expiry before deadline must be rejected")
	}
	request, err := ledger.Expire(record.ID, "retention-worker", record.ExpiresAt)
	if err != nil {
		t.Fatal(err)
	}
	if request.Reason != "retention expired" || request.PayloadRef != record.PayloadRef {
		t.Fatal("expiry must return a payload deletion request")
	}
	if ledger.ActiveCount() != 0 {
		t.Fatal("expired memory must leave the active index after explicit expiry")
	}
	tombstone, ok := ledger.Tombstone(record.ID)
	if !ok || tombstone.PhysicalDeleteState != "requested" {
		t.Fatal("expiry must create a pending physical deletion receipt")
	}
	if err := ledger.RecordPhysicalDeletion(record.ID, false, record.ExpiresAt.Add(time.Hour)); err != nil {
		t.Fatal(err)
	}
	tombstone, _ = ledger.Tombstone(record.ID)
	if tombstone.PhysicalDeleteState != "failed" || tombstone.CompletedAt.IsZero() {
		t.Fatal("failed local deletion must be explicit and timestamped")
	}
	if _, err := ledger.Get(record.ID, record.ExpiresAt.Add(time.Hour)); err == nil {
		t.Fatal("expired memory must no longer be readable")
	}
}
