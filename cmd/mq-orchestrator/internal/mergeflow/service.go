package mergeflow

import (
	"context"
	"errors"
	"fmt"
	"reflect"
	"regexp"
	"strings"
	"sync"

	"github.com/Ivan-VHS/SAM/cmd/mq-orchestrator/internal/mergegate"
)

type Phase string
type MergeMethod string

const (
	PhaseQueued    Phase = "queued"
	PhaseRequested Phase = "auto_merge_requested"

	MergeMethodMerge  MergeMethod = "MERGE"
	MergeMethodSquash MergeMethod = "SQUASH"
	MergeMethodRebase MergeMethod = "REBASE"
)

var (
	ErrInvalidCandidate  = errors.New("invalid merge candidate")
	ErrQueueFull          = errors.New("merge queue capacity reached")
	ErrIdempotencyConflict = errors.New("idempotency key was reused for a different candidate")
	ErrRecordNotFound     = errors.New("merge queue record not found")
	ErrInvalidTransition  = errors.New("invalid merge queue transition")
)

var headSHA = regexp.MustCompile(`^[0-9a-fA-F]{40,64}$`)

// Candidate is a captured GitHub pull-request snapshot plus the identifiers
// required by the authenticated host adapter. NodeID is the GraphQL node ID.
type Candidate struct {
	Snapshot          mergegate.PullRequest
	Repository        string
	PullRequestNumber int
	NodeID            string
	HeadSHA           string
	MergeMethod       MergeMethod
}

// QueueRecord is a local request state. PhaseRequested means GitHub accepted
// an Auto-Merge request; it never means the pull request has merged.
type QueueRecord struct {
	IdempotencyKey string
	Candidate      Candidate
	Phase          Phase
}

type Queue struct {
	mu       sync.Mutex
	capacity int
	records  map[string]QueueRecord
	order    []string
}

func NewQueue(capacity int) (*Queue, error) {
	if capacity < 1 || capacity > 100_000 {
		return nil, errors.New("queue capacity must be between 1 and 100000")
	}
	return &Queue{
		capacity: capacity,
		records:  make(map[string]QueueRecord),
	}, nil
}

func validateCandidate(candidate Candidate) (Candidate, error) {
	repository := strings.TrimSpace(candidate.Repository)
	parts := strings.Split(repository, "/")
	if len(parts) != 2 || parts[0] == "" || parts[1] == "" ||
		strings.ContainsAny(repository, " \t\r\n") {
		return Candidate{}, fmt.Errorf("%w: repository must be owner/name", ErrInvalidCandidate)
	}
	if candidate.Snapshot.Repo != repository {
		return Candidate{}, fmt.Errorf("%w: gate snapshot repository differs from host target", ErrInvalidCandidate)
	}
	if candidate.PullRequestNumber < 1 {
		return Candidate{}, fmt.Errorf("%w: pull request number must be positive", ErrInvalidCandidate)
	}
	nodeID := strings.TrimSpace(candidate.NodeID)
	if nodeID == "" || len(nodeID) > 256 {
		return Candidate{}, fmt.Errorf("%w: GitHub GraphQL node ID is required", ErrInvalidCandidate)
	}
	sha := strings.ToLower(strings.TrimSpace(candidate.HeadSHA))
	if !headSHA.MatchString(sha) {
		return Candidate{}, fmt.Errorf("%w: head SHA must contain 40..64 hexadecimal characters", ErrInvalidCandidate)
	}
	switch candidate.MergeMethod {
	case MergeMethodMerge, MergeMethodSquash, MergeMethodRebase:
	default:
		return Candidate{}, fmt.Errorf("%w: unsupported GitHub merge method", ErrInvalidCandidate)
	}
	candidate.Repository = repository
	candidate.NodeID = nodeID
	candidate.HeadSHA = sha
	candidate.Snapshot.Labels = append([]string(nil), candidate.Snapshot.Labels...)
	return candidate, nil
}

func cloneRecord(record QueueRecord) QueueRecord {
	record.Candidate.Snapshot.Labels = append([]string(nil), record.Candidate.Snapshot.Labels...)
	return record
}

// Enqueue is bounded and idempotent. Repeating the same key and candidate
// returns the original record; reusing a key for different data is rejected.
func (queue *Queue) Enqueue(key string, candidate Candidate) (QueueRecord, error) {
	if queue == nil {
		return QueueRecord{}, errors.New("queue is nil")
	}
	key = strings.TrimSpace(key)
	if key == "" || len(key) > 128 || strings.ContainsAny(key, "\x00\r\n") {
		return QueueRecord{}, errors.New("idempotency key must contain 1..128 safe characters")
	}
	normalized, err := validateCandidate(candidate)
	if err != nil {
		return QueueRecord{}, err
	}

	queue.mu.Lock()
	defer queue.mu.Unlock()

	if existing, ok := queue.records[key]; ok {
		if !reflect.DeepEqual(existing.Candidate, normalized) {
			return QueueRecord{}, ErrIdempotencyConflict
		}
		return cloneRecord(existing), nil
	}
	if len(queue.records) >= queue.capacity {
		return QueueRecord{}, ErrQueueFull
	}

	record := QueueRecord{
		IdempotencyKey: key,
		Candidate:      normalized,
		Phase:          PhaseQueued,
	}
	queue.records[key] = record
	queue.order = append(queue.order, key)
	return cloneRecord(record), nil
}

func (queue *Queue) NextQueued() (QueueRecord, bool) {
	if queue == nil {
		return QueueRecord{}, false
	}
	queue.mu.Lock()
	defer queue.mu.Unlock()

	for _, key := range queue.order {
		record := queue.records[key]
		if record.Phase == PhaseQueued {
			return cloneRecord(record), true
		}
	}
	return QueueRecord{}, false
}

func (queue *Queue) MarkAutoMergeRequested(key string) (QueueRecord, error) {
	if queue == nil {
		return QueueRecord{}, errors.New("queue is nil")
	}
	queue.mu.Lock()
	defer queue.mu.Unlock()

	record, ok := queue.records[key]
	if !ok {
		return QueueRecord{}, ErrRecordNotFound
	}
	if record.Phase == PhaseRequested {
		return cloneRecord(record), nil
	}
	if record.Phase != PhaseQueued {
		return QueueRecord{}, ErrInvalidTransition
	}
	record.Phase = PhaseRequested
	queue.records[key] = record
	return cloneRecord(record), nil
}

// AutoMergeActuator is the sole external side-effect boundary. Implementations
// may request GitHub Auto-Merge, but must not perform an immediate merge. The
// idempotency key lets the authenticated adapter reconcile ambiguous retries.
type AutoMergeActuator interface {
	RequestAutoMerge(
		ctx context.Context,
		idempotencyKey string,
		nodeID string,
		method MergeMethod,
		expectedHeadSHA string,
	) error
}

type Service struct {
	Queue    *Queue
	Actuator AutoMergeActuator

	dispatchMu sync.Mutex
}

// Admit evaluates the canonical pure gate before the candidate enters the queue.
// A denied decision never creates a queue record.
func (service *Service) Admit(key string, candidate Candidate) (QueueRecord, mergegate.GateDecision, error) {
	if service == nil || service.Queue == nil {
		return QueueRecord{}, mergegate.GateDecision{}, errors.New("mergeflow queue is required")
	}
	decision := mergegate.EvaluateCanQueue(candidate.Snapshot)
	if !decision.Allowed {
		return QueueRecord{}, decision, nil
	}
	record, err := service.Queue.Enqueue(key, candidate)
	return record, decision, err
}

// DispatchNext asks the host to enable Auto-Merge for one queued candidate.
// On adapter failure the record remains queued for a safe retry. A successful
// call advances only to auto_merge_requested, never to merged.
func (service *Service) DispatchNext(ctx context.Context) (QueueRecord, bool, error) {
	if service == nil || service.Queue == nil || service.Actuator == nil {
		return QueueRecord{}, false, errors.New("queue and Auto-Merge actuator are required")
	}

	service.dispatchMu.Lock()
	defer service.dispatchMu.Unlock()

	record, ok := service.Queue.NextQueued()
	if !ok {
		return QueueRecord{}, false, nil
	}
	if err := service.Actuator.RequestAutoMerge(
		ctx,
		record.IdempotencyKey,
		record.Candidate.NodeID,
		record.Candidate.MergeMethod,
		record.Candidate.HeadSHA,
	); err != nil {
		return record, false, err
	}

	requested, err := service.Queue.MarkAutoMergeRequested(record.IdempotencyKey)
	if err != nil {
		return record, false, err
	}
	return requested, true, nil
}
