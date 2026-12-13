// Package agency provides a local-first, explainable control plane for SAM.
// It evaluates policy and prepares actions; it never talks to GitHub or merges PRs.
package agency

import (
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"errors"
	"fmt"
	"sort"
)

const Schema = "sam.human-agency.v1"

var (
	ErrStale      = errors.New("stale workspace revision")
	ErrDenied     = errors.New("capability denied")
	ErrNeedsHuman = errors.New("explicit human confirmation required")
	ErrUnknown    = errors.New("unknown or consumed token")
	ErrInvalid    = errors.New("invalid agency contract")
)

type Snapshot struct {
	Revision uint64
	Author   string
	Reason   string
	AtMS     int64
	State    map[string]string
}

type Workspace struct {
	State    map[string]string
	History  []Snapshot
	previews map[uint64]preview
	next     uint64
}

type preview struct {
	base  uint64
	state map[string]string
}

func NewWorkspace(initial map[string]string) *Workspace {
	state := clone(initial)
	if state == nil {
		state = map[string]string{}
	}
	return &Workspace{
		State: state,
		History: []Snapshot{{Revision: 0, Author: "system", Reason: "initial", State: clone(state)}},
		previews: map[uint64]preview{}, next: 1,
	}
}

func (w *Workspace) Revision() uint64 { return w.History[len(w.History)-1].Revision }

func (w *Workspace) Commit(updates map[string]string, removals []string,
	author, reason string, atMS int64, expected uint64) (uint64, error) {
	if author == "" || reason == "" || atMS < 0 {
		return 0, ErrInvalid
	}
	if expected != w.Revision() {
		return 0, ErrStale
	}
	next := clone(w.State)
	for _, key := range removals {
		delete(next, key)
	}
	for key, value := range updates {
		next[key] = value
	}
	return w.append(next, author, reason, atMS)
}

func (w *Workspace) Preview(updates map[string]string, removals []string) uint64 {
	next := clone(w.State)
	for _, key := range removals {
		delete(next, key)
	}
	for key, value := range updates {
		next[key] = value
	}
	token := w.next
	w.next++
	w.previews[token] = preview{base: w.Revision(), state: next}
	return token
}

func (w *Workspace) AcceptPreview(token uint64, author string, atMS int64) (uint64, error) {
	staged, ok := w.previews[token]
	if !ok {
		return 0, ErrUnknown
	}
	delete(w.previews, token)
	if staged.base != w.Revision() {
		return 0, ErrStale
	}
	return w.append(staged.state, author, "apply SAM planning preview", atMS)
}

func (w *Workspace) Restore(revision uint64, author string, atMS int64) (uint64, error) {
	for _, item := range w.History {
		if item.Revision == revision {
			return w.append(clone(item.State), author, fmt.Sprintf("restore revision %d", revision), atMS)
		}
	}
	return 0, ErrUnknown
}

func (w *Workspace) append(state map[string]string, author, reason string, atMS int64) (uint64, error) {
	if author == "" || atMS < 0 {
		return 0, ErrInvalid
	}
	revision := w.Revision() + 1
	w.State = clone(state)
	w.History = append(w.History, Snapshot{Revision: revision, Author: author,
		Reason: reason, AtMS: atMS, State: clone(state)})
	return revision, nil
}

type exportBody struct {
	Schema   string
	Revision uint64
	State    map[string]string
	History  []Snapshot
}
type exportEnvelope struct {
	Body   exportBody
	SHA256 string
}

func (w *Workspace) ExportOpen() ([]byte, error) {
	body := exportBody{Schema: Schema, Revision: w.Revision(),
		State: clone(w.State), History: w.History}
	raw, err := json.Marshal(body)
	if err != nil {
		return nil, err
	}
	sum := sha256.Sum256(raw)
	return json.Marshal(exportEnvelope{Body: body, SHA256: hex.EncodeToString(sum[:])})
}

func ImportOpen(data []byte) (*Workspace, error) {
	var envelope exportEnvelope
	if err := json.Unmarshal(data, &envelope); err != nil {
		return nil, err
	}
	if envelope.Body.Schema != Schema || len(envelope.Body.History) == 0 {
		return nil, ErrInvalid
	}
	raw, err := json.Marshal(envelope.Body)
	if err != nil {
		return nil, err
	}
	sum := sha256.Sum256(raw)
	if hex.EncodeToString(sum[:]) != envelope.SHA256 {
		return nil, errors.New("SAM agency export integrity check failed")
	}
	last := envelope.Body.History[len(envelope.Body.History)-1]
	if last.Revision != envelope.Body.Revision || !equal(last.State, envelope.Body.State) {
		return nil, ErrInvalid
	}
	for i := 1; i < len(envelope.Body.History); i++ {
		if envelope.Body.History[i-1].Revision >= envelope.Body.History[i].Revision {
			return nil, ErrInvalid
		}
	}
	w := NewWorkspace(envelope.Body.State)
	w.History = envelope.Body.History
	w.State = clone(envelope.Body.State)
	return w, nil
}

type SharedOperation struct {
	Key    string
	Value  string
	Actor  string
	Clock  uint64
}

type SharedState map[string]SharedOperation

func (state SharedState) Merge(operation SharedOperation) error {
	if operation.Key == "" || operation.Actor == "" {
		return ErrInvalid
	}
	old, exists := state[operation.Key]
	if !exists || operation.Clock > old.Clock ||
		(operation.Clock == old.Clock && operation.Actor > old.Actor) {
		state[operation.Key] = operation
	}
	return nil
}

type Factor struct {
	Name   string
	Source string
	Weight int
}

func Explain(decision string, factors []Factor) map[string]any {
	rows := append([]Factor(nil), factors...)
	sort.Slice(rows, func(i, j int) bool {
		ai, aj := abs(rows[i].Weight), abs(rows[j].Weight)
		if ai == aj {
			return rows[i].Name < rows[j].Name
		}
		return ai > aj
	})
	sources := make([]string, 0, len(rows))
	seen := map[string]bool{}
	for _, row := range rows {
		if row.Source != "" && !seen[row.Source] {
			seen[row.Source] = true
			sources = append(sources, row.Source)
		}
	}
	sort.Strings(sources)
	return map[string]any{"decision": decision, "factors": rows, "evidence_sources": sources}
}

func abs(value int) int {
	if value < 0 {
		return -value
	}
	return value
}

type GateFacts struct {
	Open                  bool
	Draft                 bool
	ConventionalTitle     bool
	ChecksPresent         bool
	ChecksGreen           bool
	ApprovalCount         int
	RequiredApprovals     int
	ReviewsResolved       bool
	AutoMergeIntent       bool
	BlockingLabels        []string
	RepositoryPolicyKnown bool
}

type GateDecision struct {
	Eligible bool
	Reasons  []string
}

func EvaluateQueue(f GateFacts) GateDecision {
	reasons := []string{}
	if !f.Open { reasons = append(reasons, "pr_not_open") }
	if f.Draft { reasons = append(reasons, "draft_pr") }
	if !f.ConventionalTitle { reasons = append(reasons, "title_policy_failed") }
	if !f.ChecksPresent { reasons = append(reasons, "checks_missing") }
	if !f.ChecksGreen { reasons = append(reasons, "checks_not_green") }
	if f.ApprovalCount < f.RequiredApprovals { reasons = append(reasons, "approval_missing") }
	if !f.ReviewsResolved { reasons = append(reasons, "review_threads_unresolved") }
	if !f.AutoMergeIntent { reasons = append(reasons, "automerge_not_requested") }
	if len(f.BlockingLabels) != 0 { reasons = append(reasons, "blocking_label_present") }
	if !f.RepositoryPolicyKnown { reasons = append(reasons, "repository_policy_unknown") }
	sort.Strings(reasons)
	return GateDecision{Eligible: len(reasons) == 0, Reasons: reasons}
}

type Proposal struct {
	ID           string
	Action       string
	Summary      string
	Irreversible bool
	Pending      bool
}

func NewProposal(id, action, summary string, irreversible bool) (Proposal, error) {
	if id == "" || action == "" || summary == "" || !irreversible {
		return Proposal{}, ErrInvalid
	}
	return Proposal{ID: id, Action: action, Summary: summary,
		Irreversible: true, Pending: true}, nil
}

func (p *Proposal) Confirm(humanConfirmed bool) error {
	if !p.Pending || !p.Irreversible {
		return ErrUnknown
	}
	if !humanConfirmed {
		return ErrNeedsHuman
	}
	p.Pending = false
	return nil
}

type AttentionBudget struct {
	Day  string
	Used uint32
}

func (b *AttentionBudget) Admit(day string, limit uint32, urgent bool) bool {
	if day == "" { return false }
	if b.Day != day {
		b.Day, b.Used = day, 0
	}
	if urgent { return true }
	if b.Used >= limit { return false }
	b.Used++
	return true
}

type PrivacyReceipt struct {
	Subject, DataClass, Purpose, Destination string
	AtMS int64
}
type PrivacyLedger struct { rows []PrivacyReceipt }

func (l *PrivacyLedger) Record(row PrivacyReceipt) error {
	if row.Subject == "" || row.DataClass == "" || row.Purpose == "" || row.Destination == "" || row.AtMS < 0 {
		return ErrInvalid
	}
	l.rows = append(l.rows, row)
	return nil
}
func (l *PrivacyLedger) Inspect(subject string) []PrivacyReceipt {
	out := []PrivacyReceipt{}
	for _, row := range l.rows { if row.Subject == subject { out = append(out, row) } }
	return out
}
func (l *PrivacyLedger) Forget(subject string) {
	kept := l.rows[:0]
	for _, row := range l.rows { if row.Subject != subject { kept = append(kept, row) } }
	l.rows = kept
}

type Memory struct {
	Value, Subject, Scope, Consumer string
	ExpiresMS int64
}
type MemoryStore map[string]Memory

func (m MemoryStore) Put(key string, value Memory) error {
	if key == "" || value.Subject == "" || value.Scope == "" || value.Consumer == "" || value.ExpiresMS < 0 {
		return ErrInvalid
	}
	m[key] = value
	return nil
}
func (m MemoryStore) Recall(key, scope, consumer string, nowMS int64) (string, bool) {
	value, ok := m[key]
	if !ok || value.Scope != scope || value.Consumer != consumer || nowMS > value.ExpiresMS {
		return "", false
	}
	return value.Value, true
}
func (m MemoryStore) ForgetSubject(subject string) {
	for key, value := range m { if value.Subject == subject { delete(m, key) } }
}

func ValidateExtension(actions, requested, granted []string, maxSteps int) error {
	if maxSteps < 0 || len(actions) > maxSteps { return ErrDenied }
	grants := map[string]bool{}
	for _, cap := range granted { grants[cap] = true }
	for _, cap := range requested { if !grants[cap] { return ErrDenied } }
	allowed := map[string]bool{"repo.read": true, "pr.inspect": true, "gate.explain": true, "report.export": true}
	for _, action := range actions { if !allowed[action] { return ErrDenied } }
	return nil
}

type Action struct {
	Inputs, Outputs []string
	Capability string
	Irreversible bool
	Run func(map[string]string) (map[string]string, error)
}
type Registry struct { actions map[string]Action }

func NewRegistry() *Registry { return &Registry{actions: map[string]Action{}} }
func (r *Registry) Register(name string, action Action) error {
	if name == "" || action.Capability == "" || action.Run == nil { return ErrInvalid }
	if _, exists := r.actions[name]; exists { return ErrInvalid }
	r.actions[name] = action
	return nil
}
func (r *Registry) ExecuteChain(names []string, input map[string]string, grants []string) (map[string]string, error) {
	values := clone(input)
	allowed := map[string]bool{}
	for _, cap := range grants { allowed[cap] = true }
	for _, name := range names {
		action, ok := r.actions[name]
		if !ok { return nil, ErrUnknown }
		if !allowed[action.Capability] { return nil, ErrDenied }
		if action.Irreversible { return nil, ErrNeedsHuman }
		for _, key := range action.Inputs { if _, exists := values[key]; !exists { return nil, ErrInvalid } }
		output, err := action.Run(clone(values))
		if err != nil { return nil, err }
		if len(output) != len(action.Outputs) { return nil, ErrInvalid }
		for _, key := range action.Outputs { if _, exists := output[key]; !exists { return nil, ErrInvalid } }
		for key, value := range output { values[key] = value }
	}
	return values, nil
}

func clone(input map[string]string) map[string]string {
	out := make(map[string]string, len(input))
	for key, value := range input { out[key] = value }
	return out
}
func equal(a, b map[string]string) bool {
	if len(a) != len(b) { return false }
	for key, value := range a { if b[key] != value { return false } }
	return true
}
