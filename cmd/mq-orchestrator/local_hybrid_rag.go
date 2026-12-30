package main

import (
	"context"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"errors"
	"fmt"
	"hash/fnv"
	"math"
	"sort"
	"strings"
	"time"
	"unicode"
	"sync"
)

const (
	hybridRAGSchema = "sam.hybrid-rag.v1"
	maxRAGDocuments = 10_000
	maxRAGDocumentBytes = 1 << 20
	maxRAGQueryBytes = 16 << 10
	maxRAGEmbeddingDimensions = 4096
)

type TextEmbeddingProvider interface {
	Embed(context.Context, string) ([]float64, error)
}

// ModelTextEmbedder applies deterministic feature hashing before a verified
// local dense embedding model. The hashing stage is lexical, not a claim of
// pretrained semantic tokenization; model quality is separately evaluated.
type ModelTextEmbedder struct {
	Registry *ModelRegistry
	Runtime *LocalInferenceRuntime
	ModelID string
	Version string
	Deadline time.Duration
}

func (embedder *ModelTextEmbedder) Embed(ctx context.Context, text string) ([]float64, error) {
	if embedder == nil || embedder.Registry == nil || embedder.Runtime == nil ||
		embedder.ModelID == "" || embedder.Version == "" {
		return nil, errors.New("local model embedding provider is not configured")
	}
	model, ok := embedder.Registry.Get(embedder.ModelID, embedder.Version)
	if !ok || model.Manifest.Task != "embedding" {
		return nil, errors.New("verified embedding model version is not registered")
	}
	if len(text) == 0 || len(text) > maxRAGDocumentBytes {
		return nil, errors.New("embedding text is empty or exceeds 1 MiB")
	}
	input := hashingTextFeatures(text, model.layers[0].input)
	deadline := embedder.Deadline
	if deadline <= 0 || deadline > 2*time.Minute {
		deadline = 30 * time.Second
	}
	result, err := embedder.Runtime.Infer(ctx, embedder.ModelID, embedder.Version, input, deadline)
	if err != nil {
		return nil, fmt.Errorf("local model embedding inference: %w", err)
	}
	vector, ok := normalizeEmbedding(result.Output)
	if !ok {
		return nil, errors.New("embedding model returned an invalid or zero-length vector")
	}
	return vector, nil
}

func hashingTextTokens(text string) []string {
	return strings.FieldsFunc(strings.ToLower(text), func(r rune) bool {
		return !unicode.IsLetter(r) && !unicode.IsNumber(r)
	})
}

func hashingTextFeatures(text string, dimensions int) []float64 {
	features := make([]float64, dimensions)
	tokens := hashingTextTokens(text)
	if len(tokens) == 0 || dimensions == 0 {
		return features
	}
	add := func(token string) {
		hash := fnv.New64a()
		_, _ = hash.Write([]byte(token))
		value := hash.Sum64()
		index := int(value % uint64(dimensions))
		sign := 1.0
		if value&(uint64(1)<<63) != 0 {
			sign = -1.0
		}
		features[index] += sign
	}
	for index, token := range tokens {
		add(token)
		if index+1 < len(tokens) {
			add(token + "\x00" + tokens[index+1])
		}
	}
	if normalized, ok := normalizeEmbedding(features); ok {
		return normalized
	}
	return features
}

func normalizeEmbedding(values []float64) ([]float64, bool) {
	if len(values) == 0 || len(values) > maxRAGEmbeddingDimensions {
		return nil, false
	}
	var sumSquares float64
	for _, value := range values {
		if math.IsNaN(value) || math.IsInf(value, 0) {
			return nil, false
		}
		sumSquares += value * value
	}
	if math.IsNaN(sumSquares) || math.IsInf(sumSquares, 0) || sumSquares <= 1e-24 {
		return nil, false
	}
	norm := math.Sqrt(sumSquares)
	result := make([]float64, len(values))
	for index, value := range values {
		result[index] = value / norm
	}
	return result, true
}

type RAGDocumentInput struct {
	ID string
	Scope MemoryScope
	Content string
	SourceRef string
	SourceSHA256 string
	ConsentRef string
	Purpose string
	RightsReference string
	License string
	CreatedAt time.Time
	ExpiresAt time.Time
}

type ragIndexedDocument struct {
	Record MemoryRecord
	RightsReference string
	License string
	Embedding []float64
	Terms map[string]int
	Length int
}

type hybridRAGSnapshot struct {
	Schema string
	Ledger MemoryLedgerSnapshot
	Documents []ragIndexedDocument
}

type RAGCitation struct {
	SourceRef string
	SourceSHA256 string
	ContentSHA256 string
	MemoryID string
}

type RAGSearchResult struct {
	MemoryID string
	Score float64
	Snippet string
	Citation RAGCitation
}

type HybridRAG struct {
	mu sync.RWMutex

	ledger *MemoryLedger
	payloads *EncryptedMemoryStore
	embedder TextEmbeddingProvider
	verifier MemoryConsentVerifier
	documents map[string]ragIndexedDocument
}

func NewHybridRAG(ledger *MemoryLedger, payloads *EncryptedMemoryStore,
	embedder TextEmbeddingProvider, verifier MemoryConsentVerifier) (*HybridRAG, error) {
	if ledger == nil || payloads == nil || embedder == nil || verifier == nil {
		return nil, errors.New("hybrid RAG requires a memory ledger, encrypted payload store, embedder and consent verifier")
	}
	return &HybridRAG{
		ledger: ledger, payloads: payloads, embedder: embedder, verifier: verifier,
		documents: make(map[string]ragIndexedDocument),
	}, nil
}

func ragDocumentID(id string) string { return "doc-" + id }

func contentTerms(content string) map[string]int {
	terms := make(map[string]int)
	for _, token := range hashingTextTokens(content) {
		if len(token) > 1 {
			terms[token]++
		}
	}
	return terms
}

func validateRAGDocument(input RAGDocumentInput) error {
	if !memoryObjectIDPattern.MatchString(input.ID) {
		return errors.New("RAG document ID is invalid")
	}
	if input.Scope != MemoryScopeSession && input.Scope != MemoryScopeProject && input.Scope != MemoryScopeProfile {
		return errors.New("RAG memory scope is unsupported")
	}
	if len(input.Content) == 0 || len(input.Content) > maxRAGDocumentBytes {
		return errors.New("RAG document content must be in 1..1048576 bytes")
	}
	if len(input.SourceRef) == 0 || len(input.SourceRef) > 1024 ||
		!localModelDigestPattern.MatchString(input.SourceSHA256) {
		return errors.New("RAG source reference and source SHA-256 are required")
	}
	if len(input.ConsentRef) < 3 || len(input.ConsentRef) > 256 ||
		len(input.Purpose) < 3 || len(input.Purpose) > 512 ||
		len(input.RightsReference) < 3 || len(input.RightsReference) > 512 ||
		len(input.License) < 2 || len(input.License) > 256 {
		return errors.New("RAG consent, purpose, rights reference or license is missing")
	}
	if input.CreatedAt.IsZero() || input.ExpiresAt.IsZero() ||
		!input.ExpiresAt.After(input.CreatedAt) ||
		input.ExpiresAt.Sub(input.CreatedAt) > 365*24*time.Hour {
		return errors.New("RAG retention period is invalid or exceeds one year")
	}
	return nil
}

// AddDocument embeds, encrypts and indexes one consented local document.
// The index contains hashes, vectors and term counts; plaintext content is
// kept only in the encrypted payload store.
func (rag *HybridRAG) AddDocument(ctx context.Context, input RAGDocumentInput) error {
	if rag == nil || rag.ledger == nil || rag.payloads == nil || rag.embedder == nil {
		return errors.New("hybrid RAG is not configured")
	}
	rag.mu.Lock()
	defer rag.mu.Unlock()
	if ctx == nil {
		return errors.New("RAG document context is required")
	}
	if len(rag.documents) >= maxRAGDocuments {
		return errors.New("RAG document capacity reached")
	}
	if !input.ExpiresAt.After(time.Now().UTC()) || input.CreatedAt.After(time.Now().UTC().Add(5*time.Minute)) {
		return errors.New("RAG document creation or expiry time is outside the current retention window")
	}
	if err := validateRAGDocument(input); err != nil {
		return err
	}
	if _, exists := rag.documents[input.ID]; exists {
		return errors.New("RAG document ID already exists")
	}
	embedding, err := rag.embedder.Embed(ctx, input.Content)
	if err != nil {
		return err
	}
	embedding, ok := normalizeEmbedding(embedding)
	if !ok {
		return errors.New("RAG embedder returned an invalid vector")
	}
	contentDigestBytes := sha256.Sum256([]byte(input.Content))
	contentDigest := hex.EncodeToString(contentDigestBytes[:])
	payloadID := ragDocumentID(input.ID)
	payloadDigest, err := rag.payloads.Write(payloadID, []byte(input.Content), false)
	if err != nil {
		return fmt.Errorf("store encrypted RAG payload: %w", err)
	}
	if payloadDigest != contentDigest {
		_ = rag.payloads.Delete(payloadID)
		return errors.New("encrypted RAG payload digest changed during storage")
	}
	record := MemoryRecord{
		ID: input.ID, Scope: input.Scope, Category: "semantic",
		PayloadRef: "local://rag/" + input.ID, ContentSHA256: contentDigest,
		SourceRef: input.SourceRef, SourceSHA256: strings.ToLower(input.SourceSHA256),
		ConsentRef: input.ConsentRef, Purpose: input.Purpose,
		CreatedAt: input.CreatedAt, ExpiresAt: input.ExpiresAt,
	}
	if err := rag.ledger.Store(record, rag.verifier); err != nil {
		_ = rag.payloads.Delete(payloadID)
		return fmt.Errorf("admit RAG memory: %w", err)
	}
	rag.documents[input.ID] = ragIndexedDocument{
		Record: record, RightsReference: input.RightsReference, License: input.License,
		Embedding: embedding, Terms: contentTerms(input.Content), Length: len(hashingTextTokens(input.Content)),
	}
	if err := rag.persistSnapshot(); err != nil {
		delete(rag.documents, input.ID)
		request, revokeErr := rag.ledger.Revoke(input.ID, "rag-index-rollback", "RAG index persistence failed", time.Now().UTC())
		if revokeErr == nil {
			_ = rag.payloads.Delete(payloadID)
			_ = rag.ledger.RecordPhysicalDeletion(request.MemoryID, true, time.Now().UTC())
		}
		return fmt.Errorf("persist RAG index: %w", err)
	}
	return nil
}

func (rag *HybridRAG) persistSnapshot() error {
	ledgerSnapshot, err := rag.ledger.Snapshot()
	if err != nil {
		return err
	}
	snapshot := hybridRAGSnapshot{
		Schema: hybridRAGSchema,
		Ledger: ledgerSnapshot,
		Documents: make([]ragIndexedDocument, 0, len(rag.documents)),
	}
	for _, document := range rag.documents {
		snapshot.Documents = append(snapshot.Documents, document)
	}
	sort.Slice(snapshot.Documents, func(i, j int) bool {
		return snapshot.Documents[i].Record.ID < snapshot.Documents[j].Record.ID
	})
	encoded, err := json.Marshal(snapshot)
	if err != nil {
		return fmt.Errorf("encode RAG snapshot: %w", err)
	}
	if len(encoded) > 8<<20 {
		return errors.New("RAG index snapshot exceeds 8 MiB")
	}
	if _, err := rag.payloads.Write("rag-index", encoded, true); err != nil {
		return fmt.Errorf("encrypt RAG index snapshot: %w", err)
	}
	return nil
}

// Restore rebuilds the in-memory retrieval index only after the encrypted
// snapshot, consent receipts, metadata and every referenced payload are checked.
func (rag *HybridRAG) Restore() error {
	if rag == nil || rag.ledger == nil || rag.payloads == nil || rag.verifier == nil {
		return errors.New("hybrid RAG is not configured")
	}
	rag.mu.Lock()
	defer rag.mu.Unlock()
	raw, _, err := rag.payloads.Load("rag-index", "")
	if err != nil {
		return fmt.Errorf("load encrypted RAG index: %w", err)
	}
	decoder := json.NewDecoder(strings.NewReader(string(raw)))
	decoder.DisallowUnknownFields()
	var snapshot hybridRAGSnapshot
	if err := decoder.Decode(&snapshot); err != nil {
		return fmt.Errorf("decode RAG index: %w", err)
	}
	if snapshot.Schema != hybridRAGSchema || len(snapshot.Documents) > maxRAGDocuments {
		return errors.New("RAG snapshot schema or document count is invalid")
	}
	candidateLedger := NewMemoryLedger()
	if err := candidateLedger.Restore(snapshot.Ledger, rag.verifier); err != nil {
		return fmt.Errorf("restore consent ledger: %w", err)
	}
	restored := make(map[string]ragIndexedDocument, len(snapshot.Documents))
	for _, document := range snapshot.Documents {
		record := document.Record
		if _, exists := restored[record.ID]; exists {
			return errors.New("RAG snapshot contains duplicate document IDs")
		}
		ledgerRecord, err := candidateLedger.Get(record.ID, time.Now().UTC())
		if err != nil || ledgerRecord.ContentSHA256 != record.ContentSHA256 ||
			ledgerRecord.SourceSHA256 != record.SourceSHA256 || ledgerRecord.PayloadRef != record.PayloadRef {
			return fmt.Errorf("RAG memory %q is not present in the restored consent ledger", record.ID)
		}
		if document.RightsReference == "" || document.License == "" ||
			document.Length < 1 || len(document.Terms) > 100_000 {
			return fmt.Errorf("RAG memory %q has invalid rights or term metadata", record.ID)
		}
		if _, ok := normalizeEmbedding(document.Embedding); !ok {
			return fmt.Errorf("RAG memory %q has an invalid embedding", record.ID)
		}
		payload, digest, err := rag.payloads.Load(ragDocumentID(record.ID), record.ContentSHA256)
		if err != nil {
			return fmt.Errorf("restore RAG payload %q: %w", record.ID, err)
		}
		terms := contentTerms(string(payload))
		if digest != record.ContentSHA256 || len(terms) == 0 {
			return fmt.Errorf("RAG payload %q failed its content or token validation", record.ID)
		}
		document.Terms = terms
		document.Length = len(hashingTextTokens(string(payload)))
		restored[record.ID] = document
	}
	if err := rag.ledger.Restore(snapshot.Ledger, rag.verifier); err != nil {
		return fmt.Errorf("commit restored consent ledger: %w", err)
	}
	rag.documents = restored
	return nil
}

// Delete creates a terminal revocation tombstone, removes the entry from the
// encrypted index, then deletes the encrypted payload and records the outcome.
func (rag *HybridRAG) Delete(id, actor, reason string, now time.Time) error {
	if rag == nil || rag.ledger == nil || rag.payloads == nil {
		return errors.New("hybrid RAG is not configured")
	}
	rag.mu.Lock()
	defer rag.mu.Unlock()
	document, exists := rag.documents[id]
	if !exists {
		return errors.New("RAG document not found")
	}
	request, err := rag.ledger.Revoke(id, actor, reason, now)
	if err != nil {
		return err
	}
	delete(rag.documents, id)
	if err := rag.persistSnapshot(); err != nil {
		rag.documents[id] = document
		return fmt.Errorf("persist RAG deletion tombstone: %w", err)
	}
	deleteErr := rag.payloads.Delete(ragDocumentID(id))
	completedAt := time.Now().UTC()
	if recordErr := rag.ledger.RecordPhysicalDeletion(id, deleteErr == nil, completedAt); recordErr != nil {
		return fmt.Errorf("record physical deletion result: %w", recordErr)
	}
	if err := rag.persistSnapshot(); err != nil {
		return fmt.Errorf("persist physical deletion receipt: %w", err)
	}
	if deleteErr != nil {
		return fmt.Errorf("delete encrypted RAG payload %q: %w", request.PayloadRef, deleteErr)
	}
	return nil
}

func bm25Score(query []string, document ragIndexedDocument, documentFrequency map[string]int, documentCount int, averageLength float64) float64 {
	const k1 = 1.2
	const b = 0.75
	length := float64(document.Length)
	if length <= 0 || averageLength <= 0 {
		return 0
	}
	var score float64
	seen := make(map[string]struct{}, len(query))
	for _, term := range query {
		if _, exists := seen[term]; exists {
			continue
		}
		seen[term] = struct{}{}
		frequency := document.Terms[term]
		if frequency == 0 {
			continue
		}
		df := float64(documentFrequency[term])
		n := float64(documentCount)
		idf := math.Log(1 + (n-df+0.5)/(df+0.5))
		tf := float64(frequency)
		score += idf * (tf * (k1 + 1)) / (tf + k1*(1-b+b*length/averageLength))
	}
	return score
}

func cosineNormalized(left, right []float64) float64 {
	if len(left) == 0 || len(left) != len(right) {
		return 0
	}
	var dot float64
	for index := range left {
		dot += left[index] * right[index]
	}
	if math.IsNaN(dot) || math.IsInf(dot, 0) {
		return 0
	}
	return math.Max(-1, math.Min(1, dot))
}

func ragSnippet(content, query string, maximumRunes int) string {
	runes := []rune(content)
	if len(runes) <= maximumRunes {
		return content
	}
	queryTokens := hashingTextTokens(query)
	lower := strings.ToLower(content)
	startByte := 0
	for _, token := range queryTokens {
		if index := strings.Index(lower, token); index >= 0 {
			startByte = index
			break
		}
	}
	startRune := len([]rune(content[:startByte]))
	startRune -= maximumRunes / 4
	if startRune < 0 {
		startRune = 0
	}
	endRune := startRune + maximumRunes
	if endRune > len(runes) {
		endRune = len(runes)
		startRune = endRune - maximumRunes
		if startRune < 0 {
			startRune = 0
		}
	}
	return string(runes[startRune:endRune])
}

func (rag *HybridRAG) Search(ctx context.Context, query string, limit int) ([]RAGSearchResult, error) {
	if rag == nil || rag.embedder == nil || rag.ledger == nil || rag.payloads == nil {
		return nil, errors.New("hybrid RAG is not configured")
	}
	rag.mu.RLock()
	defer rag.mu.RUnlock()
	if ctx == nil || strings.TrimSpace(query) == "" || len(query) > maxRAGQueryBytes {
		return nil, errors.New("RAG query is empty or exceeds the supported limit")
	}
	if limit <= 0 {
		limit = 5
	}
	if limit > 20 {
		limit = 20
	}
	queryTerms := hashingTextTokens(query)
	if len(queryTerms) == 0 {
		return nil, errors.New("RAG query contains no searchable terms")
	}
	queryEmbedding, err := rag.embedder.Embed(ctx, query)
	if err != nil {
		return nil, err
	}
	queryEmbedding, ok := normalizeEmbedding(queryEmbedding)
	if !ok {
		return nil, errors.New("RAG query embedding is invalid")
	}

	documents := make([]ragIndexedDocument, 0, len(rag.documents))
	documentFrequency := make(map[string]int)
	totalLength := 0.0
	for _, document := range rag.documents {
		if _, err := rag.ledger.Get(document.Record.ID, time.Now().UTC()); err != nil {
			continue
		}
		documents = append(documents, document)
		totalLength += float64(document.Length)
		for term := range document.Terms {
			documentFrequency[term]++
		}
	}
	if len(documents) == 0 {
		return []RAGSearchResult{}, nil
	}
	averageLength := totalLength / float64(len(documents))
	type scoredDocument struct {
		document ragIndexedDocument
		score float64
	}
	scored := make([]scoredDocument, 0, len(documents))
	for _, document := range documents {
		lexical := bm25Score(queryTerms, document, documentFrequency, len(documents), averageLength)
		lexicalNormalized := lexical / (lexical + 5)
		vector := math.Max(0, cosineNormalized(queryEmbedding, document.Embedding))
		score := 0.55*vector + 0.45*lexicalNormalized
		if score > 0 {
			scored = append(scored, scoredDocument{document: document, score: score})
		}
	}
	sort.Slice(scored, func(i, j int) bool {
		if scored[i].score == scored[j].score {
			return scored[i].document.Record.ID < scored[j].document.Record.ID
		}
		return scored[i].score > scored[j].score
	})
	if len(scored) > limit {
		scored = scored[:limit]
	}
	results := make([]RAGSearchResult, 0, len(scored))
	for _, item := range scored {
		content, _, err := rag.payloads.Load(ragDocumentID(item.document.Record.ID), item.document.Record.ContentSHA256)
		if err != nil {
			return nil, fmt.Errorf("load RAG result payload %q: %w", item.document.Record.ID, err)
		}
		record := item.document.Record
		results = append(results, RAGSearchResult{
			MemoryID: record.ID, Score: item.score,
			Snippet: ragSnippet(string(content), query, 420),
			Citation: RAGCitation{
				SourceRef: record.SourceRef, SourceSHA256: record.SourceSHA256,
				ContentSHA256: record.ContentSHA256, MemoryID: record.ID,
			},
		})
	}
	return results, nil
}

// Expire removes every document whose approved retention window has elapsed.
 // This is invoked by the host's scheduled maintenance worker; the RAG package
 // itself does not create a hidden background goroutine.
 func (rag *HybridRAG) Expire(now time.Time) ([]string, error) {
	if rag == nil || now.IsZero() {
		return nil, errors.New("hybrid RAG and an expiry timestamp are required")
	}
	rag.mu.RLock()
	ids := make([]string, 0)
	for id, document := range rag.documents {
		if !document.Record.ExpiresAt.After(now) {
			ids = append(ids, id)
		}
	}
	rag.mu.RUnlock()
	sort.Strings(ids)
	expired := make([]string, 0, len(ids))
	for _, id := range ids {
		if err := rag.Delete(id, "retention-policy", "approved retention period expired", now); err != nil {
			return expired, fmt.Errorf("expire RAG memory %q: %w", id, err)
		}
		expired = append(expired, id)
	}
	return expired, nil
}

func (rag *HybridRAG) SaveSnapshot() error {
	if rag == nil {
		return errors.New("hybrid RAG is not configured")
	}
	rag.mu.Lock()
	defer rag.mu.Unlock()
	return rag.persistSnapshot()
}

func (rag *HybridRAG) DocumentCount() int {
	if rag == nil {
		return 0
	}
	rag.mu.RLock()
	defer rag.mu.RUnlock()
	return len(rag.documents)
}
