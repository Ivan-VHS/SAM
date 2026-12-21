use std::collections::BTreeMap;

pub const MAX_FEATURES: usize = 65_536;
pub const MAX_EVIDENCE_REFS: usize = 64;
pub const MAX_PREMISES: usize = 64;

#[derive(Debug, Clone, PartialEq)]
pub enum CognitiveError {
    EmptyInput,
    InputTooLarge,
    NonFiniteInput,
    InvalidConfidence,
    InvalidEvidence,
    MissingPremise,
    PremiseNotSupported,
    DuplicateClaim,
    UnknownClaim,
    InvalidComposition,
    MissingCounterexample,
}

#[derive(Debug, Clone, PartialEq)]
pub struct NumericFeatures {
    pub count: usize,
    pub sum: f64,
    pub zero_count: usize,
    pub support: Vec<usize>,
    pub minimum: f64,
    pub maximum: f64,
}

pub fn extract_features(values: &[f64]) -> Result<NumericFeatures, CognitiveError> {
    if values.is_empty() { return Err(CognitiveError::EmptyInput); }
    if values.len() > MAX_FEATURES { return Err(CognitiveError::InputTooLarge); }
    let mut sum = 0.0_f64;
    let mut zero_count = 0_usize;
    let mut support = Vec::new();
    let mut minimum = f64::INFINITY;
    let mut maximum = f64::NEG_INFINITY;
    for (index, value) in values.iter().copied().enumerate() {
        if !value.is_finite() { return Err(CognitiveError::NonFiniteInput); }
        sum += value;
        if !sum.is_finite() { return Err(CognitiveError::NonFiniteInput); }
        if value == 0.0 { zero_count += 1; } else { support.push(index); }
        minimum = minimum.min(value);
        maximum = maximum.max(value);
    }
    Ok(NumericFeatures {
        count: values.len(), sum, zero_count, support, minimum, maximum,
    })
}

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Comparison {
    Less,
    Equal,
    Greater,
}

pub fn compare_values(left: f64, right: f64) -> Result<Comparison, CognitiveError> {
    if !left.is_finite() || !right.is_finite() {
        return Err(CognitiveError::NonFiniteInput);
    }
    Ok(if left < right {
        Comparison::Less
    } else if left > right {
        Comparison::Greater
    } else {
        Comparison::Equal
    })
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct TypedStep {
    pub id: String,
    pub input_type: String,
    pub output_type: String,
}

pub fn compose_steps(steps: &[TypedStep]) -> Result<Vec<String>, CognitiveError> {
    if steps.is_empty() { return Err(CognitiveError::InvalidComposition); }
    let mut trace = Vec::with_capacity(steps.len());
    for (index, step) in steps.iter().enumerate() {
        if step.id.is_empty() || step.input_type.is_empty() || step.output_type.is_empty() {
            return Err(CognitiveError::InvalidComposition);
        }
        if index > 0 && steps[index - 1].output_type != step.input_type {
            return Err(CognitiveError::InvalidComposition);
        }
        trace.push(step.id.clone());
    }
    Ok(trace)
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct EvidenceRef {
    pub id: String,
    pub source_ref: String,
    pub sha256: String,
    pub source_version: String,
}

impl EvidenceRef {
    fn validate(&self) -> bool {
        !self.id.is_empty()
            && !self.source_ref.is_empty()
            && !self.source_version.is_empty()
            && self.sha256.len() == 64
            && self.sha256.bytes().all(|byte| byte.is_ascii_hexdigit() && !byte.is_ascii_uppercase())
    }
}

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum EpistemicStatus {
    Hypothesis,
    EvidenceBacked,
    FormalVerified,
    Refuted,
    Superseded,
}

#[derive(Debug, Clone, PartialEq)]
pub struct CognitiveClaim {
    pub id: String,
    pub statement: String,
    pub confidence_ppm: u32,
    pub uncertainty_ppm: u32,
    pub evidence: Vec<EvidenceRef>,
    pub premises: Vec<String>,
    pub rule_id: Option<String>,
    pub status: EpistemicStatus,
    pub revision: u32,
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct RevisionRecord {
    pub old_claim_id: String,
    pub new_claim_id: String,
    pub counterexample: EvidenceRef,
    pub reason: String,
}

/// A stable, serializable explanation of why a cognitive claim exists.
#[derive(Debug, Clone, PartialEq)]
pub struct ClaimExplanation {
    pub id: String,
    pub statement: String,
    pub status: EpistemicStatus,
    pub confidence_ppm: u32,
    pub uncertainty_ppm: u32,
    pub evidence: Vec<EvidenceRef>,
    pub premises: Vec<String>,
    pub rule_id: Option<String>,
    pub revision: u32,
}

#[derive(Debug, Default)]
pub struct CognitiveLedger {
    claims: BTreeMap<String, CognitiveClaim>,
    revisions: Vec<RevisionRecord>,
}

impl CognitiveLedger {
    pub fn new() -> Self { Self::default() }

    pub fn add_hypothesis(
        &mut self,
        id: &str,
        statement: &str,
        confidence_ppm: u32,
        uncertainty_ppm: u32,
        evidence: Vec<EvidenceRef>,
    ) -> Result<(), CognitiveError> {
        if id.is_empty() || statement.is_empty() || confidence_ppm > 1_000_000 ||
            uncertainty_ppm > 1_000_000 || confidence_ppm.saturating_add(uncertainty_ppm) > 1_000_000 {
            return Err(CognitiveError::InvalidConfidence);
        }
        if evidence.len() > MAX_EVIDENCE_REFS || evidence.iter().any(|item| !item.validate()) {
            return Err(CognitiveError::InvalidEvidence);
        }
        if self.claims.contains_key(id) { return Err(CognitiveError::DuplicateClaim); }
        self.claims.insert(id.to_string(), CognitiveClaim {
            id: id.to_string(),
            statement: statement.to_string(),
            confidence_ppm,
            uncertainty_ppm,
            evidence,
            premises: Vec::new(),
            rule_id: None,
            status: EpistemicStatus::Hypothesis,
            revision: 0,
        });
        Ok(())
    }

    pub fn support_claim(
        &mut self,
        id: &str,
        evidence: Vec<EvidenceRef>,
    ) -> Result<(), CognitiveError> {
        if evidence.is_empty() || evidence.len() > MAX_EVIDENCE_REFS ||
            evidence.iter().any(|item| !item.validate()) {
            return Err(CognitiveError::InvalidEvidence);
        }
        let claim = self.claims.get_mut(id).ok_or(CognitiveError::UnknownClaim)?;
        if claim.status != EpistemicStatus::Hypothesis {
            return Err(CognitiveError::PremiseNotSupported);
        }
        claim.evidence.extend(evidence);
        claim.status = EpistemicStatus::EvidenceBacked;
        Ok(())
    }

    pub fn infer(
        &mut self,
        id: &str,
        statement: &str,
        rule_id: &str,
        premise_ids: &[&str],
        evidence: Vec<EvidenceRef>,
    ) -> Result<(), CognitiveError> {
        if id.is_empty() || statement.is_empty() || rule_id.is_empty() ||
            premise_ids.is_empty() || premise_ids.len() > MAX_PREMISES {
            return Err(CognitiveError::MissingPremise);
        }
        if self.claims.contains_key(id) { return Err(CognitiveError::DuplicateClaim); }
        for premise_id in premise_ids {
            let premise = self.claims.get(*premise_id).ok_or(CognitiveError::MissingPremise)?;
            if !matches!(premise.status, EpistemicStatus::EvidenceBacked | EpistemicStatus::FormalVerified) {
                return Err(CognitiveError::PremiseNotSupported);
            }
        }
        if evidence.is_empty() || evidence.len() > MAX_EVIDENCE_REFS ||
            evidence.iter().any(|item| !item.validate()) {
            return Err(CognitiveError::InvalidEvidence);
        }
        self.claims.insert(id.to_string(), CognitiveClaim {
            id: id.to_string(),
            statement: statement.to_string(),
            confidence_ppm: 0,
            uncertainty_ppm: 1_000_000,
            evidence,
            premises: premise_ids.iter().map(|value| (*value).to_string()).collect(),
            rule_id: Some(rule_id.to_string()),
            status: EpistemicStatus::EvidenceBacked,
            revision: 0,
        });
        Ok(())
    }

    pub fn predict(
        &mut self,
        id: &str,
        statement: &str,
        confidence_ppm: u32,
        uncertainty_ppm: u32,
        model_id: &str,
        evidence: Vec<EvidenceRef>,
    ) -> Result<(), CognitiveError> {
        if model_id.is_empty() { return Err(CognitiveError::InvalidEvidence); }
        self.add_hypothesis(id, statement, confidence_ppm, uncertainty_ppm, evidence)?;
        if let Some(claim) = self.claims.get_mut(id) {
            claim.rule_id = Some(format!("prediction:{model_id}"));
        }
        Ok(())
    }

    pub fn revise(
        &mut self,
        old_id: &str,
        new_id: &str,
        new_statement: &str,
        counterexample: EvidenceRef,
        reason: &str,
    ) -> Result<(), CognitiveError> {
        if !counterexample.validate() || reason.is_empty() || new_statement.is_empty() {
            return Err(CognitiveError::MissingCounterexample);
        }
        if self.claims.contains_key(new_id) { return Err(CognitiveError::DuplicateClaim); }
        let old = self.claims.get(old_id).ok_or(CognitiveError::UnknownClaim)?;
        let revision = old.revision.saturating_add(1);
        let mut evidence = old.evidence.clone();
        evidence.push(counterexample.clone());
        if evidence.len() > MAX_EVIDENCE_REFS {
            return Err(CognitiveError::InvalidEvidence);
        }

        if let Some(old_claim) = self.claims.get_mut(old_id) {
            old_claim.status = EpistemicStatus::Superseded;
        }
        self.claims.insert(new_id.to_string(), CognitiveClaim {
            id: new_id.to_string(),
            statement: new_statement.to_string(),
            confidence_ppm: 0,
            uncertainty_ppm: 1_000_000,
            evidence,
            premises: vec![old_id.to_string()],
            rule_id: Some("revision:counterexample".to_string()),
            status: EpistemicStatus::Hypothesis,
            revision,
        });
        self.revisions.push(RevisionRecord {
            old_claim_id: old_id.to_string(),
            new_claim_id: new_id.to_string(),
            counterexample,
            reason: reason.to_string(),
        });
        Ok(())
    }

    pub fn explain_claim(&self, id: &str) -> Result<ClaimExplanation, CognitiveError> {
        let claim = self.claims.get(id).ok_or(CognitiveError::UnknownClaim)?;
        Ok(ClaimExplanation {
            id: claim.id.clone(),
            statement: claim.statement.clone(),
            status: claim.status,
            confidence_ppm: claim.confidence_ppm,
            uncertainty_ppm: claim.uncertainty_ppm,
            evidence: claim.evidence.clone(),
            premises: claim.premises.clone(),
            rule_id: claim.rule_id.clone(),
            revision: claim.revision,
        })
    }

    /// Return every claim explanation in stable ID order for deterministic UI rendering.
    pub fn explain_all_claims(&self) -> Vec<ClaimExplanation> {
        let mut explanations: Vec<ClaimExplanation> = self
            .claims
            .values()
            .map(|claim| ClaimExplanation {
                id: claim.id.clone(),
                statement: claim.statement.clone(),
                status: claim.status,
                confidence_ppm: claim.confidence_ppm,
                uncertainty_ppm: claim.uncertainty_ppm,
                evidence: claim.evidence.clone(),
                premises: claim.premises.clone(),
                rule_id: claim.rule_id.clone(),
                revision: claim.revision,
            })
            .collect();
        explanations.sort_by(|left, right| left.id.cmp(&right.id));
        explanations
    }

    pub fn claim(&self, id: &str) -> Option<&CognitiveClaim> {
        self.claims.get(id)
    }

    pub fn revision_count(&self) -> usize { self.revisions.len() }
    pub fn claim_count(&self) -> usize { self.claims.len() }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn evidence(id: &str, digit: char) -> EvidenceRef {
        EvidenceRef {
            id: id.to_string(),
            source_ref: "fixture:neuro-test".to_string(),
            sha256: std::iter::repeat(digit).take(64).collect(),
            source_version: "v1".to_string(),
        }
    }

    #[test]
    fn numeric_feature_extraction_is_bounded_and_explicit() {
        let features = extract_features(&[1.0, 0.0, -3.0]).unwrap();
        assert_eq!(features.count, 3);
        assert_eq!(features.sum, -2.0);
        assert_eq!(features.zero_count, 1);
        assert_eq!(features.support, vec![0, 2]);
        assert_eq!(features.minimum, -3.0);
        assert_eq!(features.maximum, 1.0);
        assert_eq!(extract_features(&[f64::NAN]), Err(CognitiveError::NonFiniteInput));
    }

    #[test]
    fn typed_composition_rejects_incompatible_edges() {
        let valid = vec![
            TypedStep { id: "parse".into(), input_type: "text".into(), output_type: "ast".into() },
            TypedStep { id: "analyze".into(), input_type: "ast".into(), output_type: "report".into() },
        ];
        assert_eq!(compose_steps(&valid).unwrap(), vec!["parse", "analyze"]);
        let invalid = vec![
            valid[0].clone(),
            TypedStep { id: "render".into(), input_type: "bytes".into(), output_type: "screen".into() },
        ];
        assert_eq!(compose_steps(&invalid), Err(CognitiveError::InvalidComposition));
    }

    #[test]
    fn inference_requires_evidence_backed_premises() {
        let mut ledger = CognitiveLedger::new();
        ledger.add_hypothesis("h1", "candidate claim", 400_000, 600_000, vec![]).unwrap();
        assert_eq!(
            ledger.infer("derived-bad", "derived", "rule.v1", &["h1"], vec![evidence("ev", 'a')]),
            Err(CognitiveError::PremiseNotSupported)
        );
        ledger.support_claim("h1", vec![evidence("ev1", 'a')]).unwrap();
        ledger.infer("derived-ok", "derived with a rule trace", "rule.v1", &["h1"], vec![evidence("ev2", 'b')]).unwrap();
        assert_eq!(ledger.claim("derived-ok").unwrap().status, EpistemicStatus::EvidenceBacked);
    }

    #[test]
    fn claim_explanation_exposes_rule_premises_evidence_and_uncertainty() {
        let mut ledger = CognitiveLedger::new();
        ledger.add_hypothesis("premise-1", "measured premise", 700_000, 100_000,
            vec![evidence("source-1", 'a')]).unwrap();
        ledger.support_claim("premise-1", vec![evidence("source-2", 'b')]).unwrap();
        ledger.infer("claim-1", "derived conclusion", "rule.release-risk.v2",
            &["premise-1"], vec![evidence("source-3", 'c')]).unwrap();

        let explanation = ledger.explain_claim("claim-1").unwrap();
        assert_eq!(explanation.id, "claim-1");
        assert_eq!(explanation.statement, "derived conclusion");
        assert_eq!(explanation.status, EpistemicStatus::EvidenceBacked);
        assert_eq!(explanation.rule_id.as_deref(), Some("rule.release-risk.v2"));
        assert_eq!(explanation.premises, vec!["premise-1"]);
        assert_eq!(explanation.evidence.iter().map(|item| item.id.as_str()).collect::<Vec<_>>(),
            vec!["source-3"]);
        assert_eq!(explanation.confidence_ppm, ledger.claim("claim-1").unwrap().confidence_ppm);
        assert_eq!(explanation.uncertainty_ppm, ledger.claim("claim-1").unwrap().uncertainty_ppm);
        assert_eq!(ledger.explain_claim("missing"), Err(CognitiveError::UnknownClaim));
    }

    #[test]
    fn all_claim_explanations_are_stable_and_read_only() {
        let mut ledger = CognitiveLedger::new();
        ledger.add_hypothesis("z-claim", "second", 700_000, 100_000,
            vec![evidence("ev-z", 'z')]).unwrap();
        ledger.add_hypothesis("a-claim", "first", 650_000, 120_000,
            vec![evidence("ev-a", 'a')]).unwrap();

        let before = ledger.explain_all_claims();
        assert_eq!(before.iter().map(|claim| claim.id.as_str()).collect::<Vec<_>>(),
            vec!["a-claim", "z-claim"]);
        assert_eq!(before, ledger.explain_all_claims());
        assert!(ledger.claim("a-claim").is_some());
    }

    #[test]
    fn prediction_remains_a_hypothesis_and_revision_keeps_history() {
        let mut ledger = CognitiveLedger::new();
        ledger.predict("forecast-1", "queue may exceed budget", 700_000, 300_000, "sam-risk.v1", vec![evidence("ev1", 'b')]).unwrap();
        assert_eq!(ledger.claim("forecast-1").unwrap().status, EpistemicStatus::Hypothesis);
        ledger.revise("forecast-1", "forecast-2", "queue remains within budget", evidence("counterexample", 'c'), "new measured evidence").unwrap();
        assert_eq!(ledger.claim("forecast-1").unwrap().status, EpistemicStatus::Superseded);
        assert_eq!(ledger.claim("forecast-2").unwrap().status, EpistemicStatus::Hypothesis);
        assert_eq!(ledger.revision_count(), 1);
        assert_eq!(ledger.claim_count(), 2);
    }
}
