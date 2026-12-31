package main

import (
	"context"
	"encoding/json"
	"errors"
	"os"
	"path/filepath"
	"strings"
	"testing"
	"time"
)

type fixtureTextEmbedder struct{}

func (fixtureTextEmbedder) Embed(_ context.Context, text string) ([]float64, error) {
	lower := strings.ToLower(text)
	switch {
	case strings.Contains(lower, "music") || strings.Contains(lower, "sample") || strings.Contains(lower, "beat"):
		return []float64{1, 0, 0}, nil
	case strings.Contains(lower, "kernel") || strings.Contains(lower, "memory") || strings.Contains(lower, "scheduler"):
		return []float64{0, 1, 0}, nil
	default:
		return []float64{0, 0, 1}, nil
	}
}

type ragConsentVerifier struct{}

func (ragConsentVerifier) VerifyMemoryConsent(record MemoryRecord) error {
	if record.ConsentRef != "consent:rag-test-approved" {
		return errors.New("consent receipt not recognized")
	}
	return nil
}

func newRAGFixture(t *testing.T) (*HybridRAG, string, []byte) {
	t.Helper()
	root := t.TempDir()
	key := []byte("0123456789abcdef0123456789abcdef")
	payloads, err := NewEncryptedMemoryStore(filepath.Join(root, "memory"), key, defaultMemoryPayloadBytes)
	if err != nil {
		t.Fatal(err)
	}
	ledger := NewMemoryLedger()
	rag, err := NewHybridRAG(ledger, payloads, fixtureTextEmbedder{}, ragConsentVerifier{})
	if err != nil {
		t.Fatal(err)
	}
	return rag, filepath.Join(root, "memory"), key
}

func ragFixtureDocument(id, content, source string) RAGDocumentInput {
	now := time.Now().UTC()
	return RAGDocumentInput{
		ID: id, Scope: MemoryScopeProject, Content: content,
		SourceRef: source, SourceSHA256: strings.Repeat("a", 64),
		ConsentRef: "consent:rag-test-approved",
		Purpose: "index approved project knowledge",
		RightsReference: "rights:project-documents-approved",
		License: "MIT",
		CreatedAt: now, ExpiresAt: now.Add(30 * 24 * time.Hour),
	}
}

func TestEncryptedMemoryStoreEncryptsAuthenticatesAndVerifiesDigest(t *testing.T) {
	root := filepath.Join(t.TempDir(), "memory")
	key := []byte("0123456789abcdef0123456789abcdef")
	store, err := NewEncryptedMemoryStore(root, key, defaultMemoryPayloadBytes)
	if err != nil {
		t.Fatal(err)
	}
	payload := []byte("private local memory must never be stored as plaintext")
	digest, err := store.Write("memory-one", payload, false)
	if err != nil {
		t.Fatal(err)
	}
	raw, err := os.ReadFile(filepath.Join(root, "memory-one.mem"))
	if err != nil {
		t.Fatal(err)
	}
	if strings.Contains(string(raw), string(payload)) {
		t.Fatal("memory payload was stored in plaintext")
	}
	loaded, loadedDigest, err := store.Load("memory-one", digest)
	if err != nil {
		t.Fatal(err)
	}
	if string(loaded) != string(payload) || loadedDigest != digest {
		t.Fatal("encrypted memory round-trip did not preserve bytes and digest")
	}
	if _, _, err := store.Load("memory-one", strings.Repeat("0", 64)); err == nil {
		t.Fatal("incorrect expected digest was accepted")
	}
	if _, err := store.Write("memory-one", []byte("overwrite"), false); err == nil {
		t.Fatal("memory object was overwritten without explicit replacement")
	}
}

func TestEncryptedMemoryStoreRejectsWrongKeyAndTampering(t *testing.T) {
	root := filepath.Join(t.TempDir(), "memory")
	key := []byte("0123456789abcdef0123456789abcdef")
	store, err := NewEncryptedMemoryStore(root, key, defaultMemoryPayloadBytes)
	if err != nil {
		t.Fatal(err)
	}
	if _, err := store.Write("record", []byte("authenticated payload"), false); err != nil {
		t.Fatal(err)
	}
	wrongKey, err := NewEncryptedMemoryStore(root, []byte("abcdef0123456789abcdef0123456789"), defaultMemoryPayloadBytes)
	if err != nil {
		t.Fatal(err)
	}
	if _, _, err := wrongKey.Load("record", ""); err == nil {
		t.Fatal("memory ciphertext was decrypted with a different key")
	}
	path := filepath.Join(root, "record.mem")
	envelope, err := os.ReadFile(path)
	if err != nil {
		t.Fatal(err)
	}
	envelope[len(envelope)-1] ^= 0x40
	if err := os.WriteFile(path, envelope, 0o600); err != nil {
		t.Fatal(err)
	}
	if _, _, err := store.Load("record", ""); err == nil {
		t.Fatal("tampered memory ciphertext passed authentication")
	}
}

func TestEncryptedMemoryStoreRejectsSymlinkObject(t *testing.T) {
	if os.PathSeparator == '\\' {
		t.Skip("symlink behavior differs on Windows")
	}
	root := filepath.Join(t.TempDir(), "memory")
	store, err := NewEncryptedMemoryStore(root, []byte("0123456789abcdef0123456789abcdef"), defaultMemoryPayloadBytes)
	if err != nil {
		t.Fatal(err)
	}
	outside := filepath.Join(t.TempDir(), "outside.mem")
	if err := os.WriteFile(outside, []byte("not a memory object"), 0o600); err != nil {
		t.Fatal(err)
	}
	if err := os.Symlink(outside, filepath.Join(root, "linked.mem")); err != nil {
		t.Fatal(err)
	}
	if _, _, err := store.Load("linked", ""); err == nil {
		t.Fatal("encrypted store followed a symlink")
	}
	if err := store.Delete("linked"); err == nil {
		t.Fatal("encrypted store deleted a linked path")
	}
}

func TestMemoryLedgerSnapshotRestoresConsentAndTombstones(t *testing.T) {
	ledger := NewMemoryLedger()
	record := validMemoryRecord()
	if err := ledger.Store(record, consentVerifierFunc(allowFixtureConsent)); err != nil {
		t.Fatal(err)
	}
	request, err := ledger.Revoke(record.ID, "operator", "explicit deletion", record.CreatedAt.Add(time.Hour))
	if err != nil {
		t.Fatal(err)
	}
	if err := ledger.RecordPhysicalDeletion(request.MemoryID, true, record.CreatedAt.Add(2*time.Hour)); err != nil {
		t.Fatal(err)
	}
	snapshot, err := ledger.Snapshot()
	if err != nil {
		t.Fatal(err)
	}
	restored := NewMemoryLedger()
	if err := restored.Restore(snapshot, consentVerifierFunc(allowFixtureConsent)); err != nil {
		t.Fatal(err)
	}
	if _, ok := restored.Tombstone(record.ID); !ok || restored.ActiveCount() != 0 {
		t.Fatal("snapshot restore lost the terminal memory tombstone")
	}
	if err := restored.Store(record, consentVerifierFunc(allowFixtureConsent)); err == nil {
		t.Fatal("restored tombstone did not prevent memory ID reuse")
	}
}

func TestHybridRAGSearchesWithVectorAndBM25AndReturnsCitations(t *testing.T) {
	rag, _, _ := newRAGFixture(t)
	if err := rag.AddDocument(context.Background(), ragFixtureDocument(
		"music-guide", "Music samples, drum breaks and beat arrangement techniques.",
		"repo:Ivan-VHS/VentuSample/docs/music-guide.md",
	)); err != nil {
		t.Fatal(err)
	}
	if err := rag.AddDocument(context.Background(), ragFixtureDocument(
		"kernel-guide", "Kernel memory management and scheduler architecture.",
		"repo:Ivan-VHS/DAK/docs/kernel-guide.md",
	)); err != nil {
		t.Fatal(err)
	}
	results, err := rag.Search(context.Background(), "music drum samples", 5)
	if err != nil {
		t.Fatal(err)
	}
	if len(results) != 1 || results[0].MemoryID != "music-guide" {
		t.Fatalf("hybrid retrieval selected the wrong document: %+v", results)
	}
	if results[0].Citation.SourceRef != "repo:Ivan-VHS/VentuSample/docs/music-guide.md" ||
		results[0].Citation.SourceSHA256 != strings.Repeat("a", 64) ||
		results[0].Citation.ContentSHA256 == "" {
		t.Fatalf("retrieval result did not preserve source provenance: %+v", results[0].Citation)
	}
	if !strings.Contains(strings.ToLower(results[0].Snippet), "music") {
		t.Fatalf("retrieval snippet does not support its query: %q", results[0].Snippet)
	}
}

func TestHybridRAGPersistsEncryptedIndexAndRestoresAfterRestart(t *testing.T) {
	rag, memoryRoot, key := newRAGFixture(t)
	document := ragFixtureDocument(
		"project-memory", "The Reaper runtime coordinates model execution and local inference.",
		"repo:Ivan-VHS/Reaper/docs/AI_UPGRADE_V2.md",
	)
	if err := rag.AddDocument(context.Background(), document); err != nil {
		t.Fatal(err)
	}
	rawIndex, err := os.ReadFile(filepath.Join(memoryRoot, "rag-index.mem"))
	if err != nil {
		t.Fatal(err)
	}
	if strings.Contains(string(rawIndex), document.Content) {
		t.Fatal("RAG index contains plaintext source content")
	}

	restartedStore, err := NewEncryptedMemoryStore(memoryRoot, key, defaultMemoryPayloadBytes)
	if err != nil {
		t.Fatal(err)
	}
	restarted, err := NewHybridRAG(NewMemoryLedger(), restartedStore, fixtureTextEmbedder{}, ragConsentVerifier{})
	if err != nil {
		t.Fatal(err)
	}
	if err := restarted.Restore(); err != nil {
		t.Fatal(err)
	}
	if restarted.DocumentCount() != 1 {
		t.Fatalf("restored RAG index has %d documents, want 1", restarted.DocumentCount())
	}
	results, err := restarted.Search(context.Background(), "Reaper runtime local inference", 3)
	if err != nil {
		t.Fatal(err)
	}
	if len(results) != 1 || results[0].MemoryID != "project-memory" {
		t.Fatalf("restored index did not return the expected evidence: %+v", results)
	}
}

func TestHybridRAGRequiresConsentAndSupportsTerminalDeletion(t *testing.T) {
	rag, memoryRoot, _ := newRAGFixture(t)
	document := ragFixtureDocument(
		"deletable", "Local memory content about a private project.",
		"repo:Ivan-VHS/SAM/docs/private-project.md",
	)
	document.ConsentRef = "consent:missing"
	if err := rag.AddDocument(context.Background(), document); err == nil {
		t.Fatal("document without a trusted consent receipt was indexed")
	}
	if _, err := os.Stat(filepath.Join(memoryRoot, "doc-deletable.mem")); !os.IsNotExist(err) {
		t.Fatal("rejected memory left an encrypted payload behind")
	}

	document = ragFixtureDocument(
		"deletable", "Local memory content about a private project.",
		"repo:Ivan-VHS/SAM/docs/private-project.md",
	)
	if err := rag.AddDocument(context.Background(), document); err != nil {
		t.Fatal(err)
	}
	now := time.Now().UTC()
	if err := rag.Delete(document.ID, "user", "user requested deletion", now); err != nil {
		t.Fatal(err)
	}
	if rag.DocumentCount() != 0 || rag.ledger.ActiveCount() != 0 {
		t.Fatal("deleted memory remained in the live index")
	}
	tombstone, ok := rag.ledger.Tombstone(document.ID)
	if !ok || tombstone.PhysicalDeleteState != "confirmed" {
		t.Fatalf("physical deletion receipt is not confirmed: %+v", tombstone)
	}
	if _, err := os.Stat(filepath.Join(memoryRoot, "doc-deletable.mem")); !os.IsNotExist(err) {
		t.Fatal("deleted memory payload remains on disk")
	}

	restartedStore, err := NewEncryptedMemoryStore(memoryRoot, []byte("0123456789abcdef0123456789abcdef"), defaultMemoryPayloadBytes)
	if err != nil {
		t.Fatal(err)
	}
	restarted, err := NewHybridRAG(NewMemoryLedger(), restartedStore, fixtureTextEmbedder{}, ragConsentVerifier{})
	if err != nil {
		t.Fatal(err)
	}
	if err := restarted.Restore(); err != nil {
		t.Fatal(err)
	}
	if _, err := restarted.ledger.Get(document.ID, time.Now().UTC()); err == nil {
		t.Fatal("restored tombstone allowed deleted memory to reappear")
	}
}


func TestHybridRAGExpiresDocumentsAndPersistsTerminalTombstones(t *testing.T) {
	rag, memoryRoot, key := newRAGFixture(t)
	document := ragFixtureDocument(
		"expiring-memory", "This approved memory has a short retention period.",
		"repo:Ivan-VHS/SAM/docs/retention-fixture.md",
	)
	document.CreatedAt = time.Now().UTC().Add(-2 * time.Hour)
	document.ExpiresAt = time.Now().UTC().Add(-time.Minute)
	if err := rag.AddDocument(context.Background(), document); err == nil {
		t.Fatal("expired document was admitted into the RAG index")
	}
	document.ExpiresAt = time.Now().UTC().Add(time.Minute)
	if err := rag.AddDocument(context.Background(), document); err != nil {
		t.Fatal(err)
	}
	expired, err := rag.Expire(time.Now().UTC().Add(2 * time.Minute))
	if err != nil {
		t.Fatal(err)
	}
	if len(expired) != 1 || expired[0] != document.ID || rag.DocumentCount() != 0 {
		t.Fatalf("retention worker did not expire the memory: %v", expired)
	}
	restartedStore, err := NewEncryptedMemoryStore(memoryRoot, key, defaultMemoryPayloadBytes)
	if err != nil {
		t.Fatal(err)
	}
	restarted, err := NewHybridRAG(NewMemoryLedger(), restartedStore, fixtureTextEmbedder{}, ragConsentVerifier{})
	if err != nil {
		t.Fatal(err)
	}
	if err := restarted.Restore(); err != nil {
		t.Fatal(err)
	}
	if _, err := restarted.ledger.Get(document.ID, time.Now().UTC()); err == nil {
		t.Fatal("expired memory reappeared after the RAG process restarted")
	}
}


func TestModelTextEmbedderUsesPinnedLocalEmbeddingRuntimeDeterministically(t *testing.T) {
	registry, model := loadFixtureModel(t)
	runtime := &LocalInferenceRuntime{Registry: registry}
	embedder := &ModelTextEmbedder{
		Registry: registry, Runtime: runtime,
		ModelID: model.Manifest.ModelID, Version: model.Manifest.Version,
		Deadline: time.Second,
	}
	first, err := embedder.Embed(context.Background(), "music samples and drum breaks")
	if err != nil {
		t.Fatal(err)
	}
	second, err := embedder.Embed(context.Background(), "music samples and drum breaks")
	if err != nil {
		t.Fatal(err)
	}
	if len(first) != 2 || len(second) != 2 || first[0] != second[0] || first[1] != second[1] {
		t.Fatalf("local embedding adapter was not deterministic: first=%v second=%v", first, second)
	}
	if _, ok := normalizeEmbedding(first); !ok {
		t.Fatal("local model embedder returned a non-normalized or invalid vector")
	}
}

func TestModelTextEmbedderRejectsNonEmbeddingModelsAndInvalidText(t *testing.T) {
	root := t.TempDir()
	writeLocalModelFixture(t, root, []float64{1, 0, 0, 1, 0, 0})
	manifestBytes, err := os.ReadFile(filepath.Join(root, "demo", "model.json"))
	if err != nil {
		t.Fatal(err)
	}
	var manifest LocalModelManifest
	if err := json.Unmarshal(manifestBytes, &manifest); err != nil {
		t.Fatal(err)
	}
	manifest.Task = "classification"
	encoded, err := json.Marshal(manifest)
	if err != nil {
		t.Fatal(err)
	}
	if err := os.WriteFile(filepath.Join(root, "demo", "model.json"), encoded, 0o600); err != nil {
		t.Fatal(err)
	}
	registry := pinnedRegistry(t, root)
	model, err := registry.Load("demo/model.json")
	if err != nil {
		t.Fatal(err)
	}
	embedder := &ModelTextEmbedder{
		Registry: registry, Runtime: &LocalInferenceRuntime{Registry: registry},
		ModelID: model.Manifest.ModelID, Version: model.Manifest.Version,
	}
	if _, err := embedder.Embed(context.Background(), "music"); err == nil {
		t.Fatal("classification model was accepted as an embedding model")
	}
}
