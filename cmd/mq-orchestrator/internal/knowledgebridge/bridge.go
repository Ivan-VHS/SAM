package knowledgebridge

import (
	"errors"
	"fmt"
	"strings"
)

const (
	RIFTRecordSchema       = "memento.rift-record.v1"
	DecisionRecordSchema   = "ynifed.decision.v1"
	DecisionLinkSchema     = "sam.memento-ynifed-link.v1"
	ProofResultSchema      = "ynifed.proof-result.v1"
	QueryPlanSchema        = "ynifed.nql-plan.v1"
	maxGraphNodes          = 10000
	maxGraphEdges          = 50000
	maxEvidenceReferences  = 1024
	maxQueryPlanLimit      = 10000
)

type MementoRecord struct {
	Schema     string   `json:"schema"`
	ID         string   `json:"id"`
	Kind       string   `json:"kind"`
	State      string   `json:"state"`
	Revision   uint64   `json:"revision"`
	References []string `json:"references"`
}

type DecisionRecord struct {
	Schema       string   `json:"schema"`
	ID           string   `json:"id"`
	Title        string   `json:"title"`
	State        string   `json:"state"`
	Revision     uint64   `json:"revision"`
	Alternatives []string `json:"alternatives"`
	EvidenceRefs []string `json:"evidence_refs"`
}

type ProofResult struct {
	Schema         string `json:"schema"`
	Outcome        string `json:"outcome"`
	ClaimSHA256    string `json:"claim_sha256"`
	EvidenceSHA256 string `json:"evidence_sha256"`
	StepBudget     uint64 `json:"step_budget"`
}

type DecisionLink struct {
	Schema       string       `json:"schema"`
	ID           string       `json:"id"`
	RIFTRecordID string       `json:"rift_record_id"`
	DecisionID   string       `json:"decision_id"`
	EvidenceRefs []string     `json:"evidence_refs"`
	Proof         *ProofResult `json:"proof,omitempty"`
	Revision      uint64       `json:"revision"`
}

type RepositoryNode struct {
	ID       string `json:"id"`
	State    string `json:"state"`
	Revision uint64 `json:"revision"`
	Ref      string `json:"ref"`
}

type RepositoryEdge struct {
	From string `json:"from"`
	To   string `json:"to"`
	Kind string `json:"kind"`
}

type QueryPlan struct {
	Schema      string   `json:"schema"`
	ID          string   `json:"id"`
	Source      string   `json:"source"`
	Operation   string   `json:"operation"`
	Projections []string `json:"projections"`
	Limit       uint64   `json:"limit"`
}

type YNQField struct {
	Name     string `json:"name"`
	Kind     string `json:"kind"`
	Required bool   `json:"required"`
}

func requiredText(value string) bool {
	return strings.TrimSpace(value) != ""
}

func validateStrings(values []string, label string, required bool) error {
	if required && len(values) == 0 {
		return fmt.Errorf("%s must not be empty", label)
	}
	if len(values) > maxEvidenceReferences {
		return fmt.Errorf("%s exceeds the bounded reference count", label)
	}
	seen := make(map[string]struct{}, len(values))
	for _, value := range values {
		if !requiredText(value) || len(value) > 2048 {
			return fmt.Errorf("%s contains an empty or oversized value", label)
		}
		if _, exists := seen[value]; exists {
			return fmt.Errorf("%s contains a duplicate value", label)
		}
		seen[value] = struct{}{}
	}
	return nil
}

func contains(values []string, target string) bool {
	for _, value := range values {
		if value == target {
			return true
		}
	}
	return false
}

func (record MementoRecord) Validate() error {
	if record.Schema != RIFTRecordSchema {
		return errors.New("unsupported MEMENTO RIFT record schema")
	}
	if !requiredText(record.ID) || len(record.ID) > 96 {
		return errors.New("RIFT record ID is required and bounded")
	}
	if !contains([]string{"note", "task", "alert", "snapshot", "decision"}, record.Kind) {
		return errors.New("unsupported RIFT record kind")
	}
	if !contains([]string{"draft", "active", "paused", "archived"}, record.State) {
		return errors.New("unsupported RIFT lifecycle state")
	}
	return validateStrings(record.References, "RIFT references", false)
}

func (record DecisionRecord) Validate() error {
	if record.Schema != DecisionRecordSchema {
		return errors.New("unsupported Ynifed decision schema")
	}
	if !requiredText(record.ID) || len(record.ID) > 128 || !requiredText(record.Title) || len(record.Title) > 2048 {
		return errors.New("decision identity and title are required and bounded")
	}
	if !contains([]string{"captured", "proposed", "active", "accepted", "rejected", "superseded"}, record.State) {
		return errors.New("unsupported Ynifed decision state")
	}
	if record.Revision == 0 {
		return errors.New("decision revision must be positive")
	}
	if err := validateStrings(record.Alternatives, "decision alternatives", false); err != nil {
		return err
	}
	return validateStrings(record.EvidenceRefs, "decision evidence references", false)
}

func (proof ProofResult) Validate() error {
	if proof.Schema != ProofResultSchema {
		return errors.New("unsupported Ynifed proof-result schema")
	}
	if !contains([]string{"PROVEN", "REFUTED", "UNKNOWN"}, proof.Outcome) {
		return errors.New("proof outcome must be PROVEN, REFUTED or UNKNOWN")
	}
	if !isSHA256(proof.ClaimSHA256) || !isSHA256(proof.EvidenceSHA256) {
		return errors.New("proof claim and evidence digests must be lowercase SHA-256")
	}
	if proof.StepBudget == 0 {
		return errors.New("proof step budget must be positive")
	}
	return nil
}

func (link DecisionLink) Validate(record MementoRecord, decision DecisionRecord) error {
	if link.Schema != DecisionLinkSchema {
		return errors.New("unsupported MEMENTO / Ynifed link schema")
	}
	if !requiredText(link.ID) || len(link.ID) > 128 || link.Revision == 0 {
		return errors.New("link identity and positive revision are required")
	}
	if err := record.Validate(); err != nil {
		return fmt.Errorf("MEMENTO record: %w", err)
	}
	if err := decision.Validate(); err != nil {
		return fmt.Errorf("Ynifed decision: %w", err)
	}
	if link.RIFTRecordID != record.ID || link.DecisionID != decision.ID {
		return errors.New("link references do not match the supplied RIFT record and decision")
	}
	if err := validateStrings(link.EvidenceRefs, "link evidence references", true); err != nil {
		return err
	}
	for _, reference := range link.EvidenceRefs {
		if !contains(record.References, reference) || !contains(decision.EvidenceRefs, reference) {
			return fmt.Errorf("evidence reference %q is not present in both source records", reference)
		}
	}
	if link.Proof != nil {
		if err := link.Proof.Validate(); err != nil {
			return err
		}
	}
	return nil
}

// ProofAdmitted reports only the strict proof gate; it does not accept a decision,
// write a RIFT record, execute a query or trigger a SAM merge action.
func (link DecisionLink) ProofAdmitted() bool {
	return link.Proof != nil && link.Proof.Validate() == nil && link.Proof.Outcome == "PROVEN"
}

func ValidateRepositoryGraph(nodes []RepositoryNode, edges []RepositoryEdge) error {
	if len(nodes) == 0 || len(nodes) > maxGraphNodes || len(edges) > maxGraphEdges {
		return errors.New("repository graph is empty or exceeds its bounded size")
	}
	nodeIDs := make(map[string]struct{}, len(nodes))
	for _, node := range nodes {
		if !requiredText(node.ID) || !requiredText(node.Ref) || len(node.ID) > 256 || len(node.Ref) > 2048 {
			return errors.New("repository graph node identity and reference are required")
		}
		if !contains([]string{"active", "archived", "frozen", "deleted"}, node.State) {
			return fmt.Errorf("repository graph node %q has an unsupported state", node.ID)
		}
		if _, exists := nodeIDs[node.ID]; exists {
			return fmt.Errorf("repository graph contains duplicate node %q", node.ID)
		}
		nodeIDs[node.ID] = struct{}{}
	}

	allowedEdges := []string{"depends_on", "relates_to", "supersedes", "blocks", "derived_from"}
	for _, edge := range edges {
		if _, ok := nodeIDs[edge.From]; !ok {
			return fmt.Errorf("repository graph edge source %q is unknown", edge.From)
		}
		if _, ok := nodeIDs[edge.To]; !ok {
			return fmt.Errorf("repository graph edge target %q is unknown", edge.To)
		}
		if edge.From == edge.To || !contains(allowedEdges, edge.Kind) {
			return errors.New("repository graph contains a self-edge or unsupported relationship")
		}
	}
	return nil
}

func (plan QueryPlan) Validate() error {
	if plan.Schema != QueryPlanSchema {
		return errors.New("unsupported Ynifed NQL plan schema")
	}
	if !requiredText(plan.ID) || !requiredText(plan.Source) {
		return errors.New("query plan identity and source are required")
	}
	if !contains([]string{"select", "explain", "validate", "plan"}, plan.Operation) {
		return errors.New("query plan operation is not read-oriented")
	}
	if err := validateStrings(plan.Projections, "query plan projections", true); err != nil {
		return err
	}
	if plan.Limit == 0 || plan.Limit > maxQueryPlanLimit {
		return errors.New("query plan limit is outside the supported bound")
	}
	return nil
}

func ValidateYNQRecord(schema []YNQField, record map[string]any) error {
	if len(schema) == 0 || len(schema) > 256 {
		return errors.New("YNQ schema is empty or oversized")
	}
	fieldByName := make(map[string]YNQField, len(schema))
	for _, field := range schema {
		if !requiredText(field.Name) || len(field.Name) > 128 ||
			!contains([]string{"text", "number", "boolean", "list", "map"}, field.Kind) {
			return fmt.Errorf("YNQ field %q has an invalid name or kind", field.Name)
		}
		if _, exists := fieldByName[field.Name]; exists {
			return fmt.Errorf("YNQ schema contains duplicate field %q", field.Name)
		}
		fieldByName[field.Name] = field
	}
	for name := range record {
		if _, exists := fieldByName[name]; !exists {
			return fmt.Errorf("YNQ record contains undeclared field %q", name)
		}
	}
	for name, field := range fieldByName {
		value, exists := record[name]
		if !exists {
			if field.Required {
				return fmt.Errorf("YNQ record is missing required field %q", name)
			}
			continue
		}
		if !matchesYNQKind(value, field.Kind) {
			return fmt.Errorf("YNQ field %q does not match declared kind %q", name, field.Kind)
		}
	}
	return nil
}

func matchesYNQKind(value any, kind string) bool {
	switch kind {
	case "text":
		_, ok := value.(string)
		return ok
	case "number":
		switch value.(type) {
		case int, int8, int16, int32, int64, uint, uint8, uint16, uint32, uint64, float32, float64:
			return true
		default:
			return false
		}
	case "boolean":
		_, ok := value.(bool)
		return ok
	case "list":
		switch value.(type) {
		case []any, []string:
			return true
		default:
			return false
		}
	case "map":
		switch value.(type) {
		case map[string]any:
			return true
		default:
			return false
		}
	default:
		return false
	}
}

func isSHA256(value string) bool {
	if len(value) != 64 {
		return false
	}
	for _, char := range value {
		if !(char >= '0' && char <= '9') && !(char >= 'a' && char <= 'f') {
			return false
		}
	}
	return true
}
