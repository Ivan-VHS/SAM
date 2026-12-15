#[path = "cognitive.rs"]
pub mod cognitive;
#[path = "linear_resource.rs"]
pub mod linear_resource;

use std::collections::{BTreeSet, HashMap, VecDeque};

#[derive(Default)]
pub struct DependencyGraph {
    reverse_adj: HashMap<String, Vec<String>>,
    all_nodes: BTreeSet<String>,
}

impl DependencyGraph {
    pub fn new() -> Self { Self::default() }

    pub fn add_dependency(&mut self, dependent: &str, dependency: &str) {
        self.all_nodes.insert(dependent.to_string());
        self.all_nodes.insert(dependency.to_string());
        self.reverse_adj
            .entry(dependency.to_string())
            .or_default()
            .push(dependent.to_string());
    }

    pub fn compute_affected<'a>(
        &self,
        direct_nodes: impl IntoIterator<Item = &'a str>,
        global_trigger: bool,
    ) -> BTreeSet<String> {
        if global_trigger {
            return self.all_nodes.clone();
        }
        let mut affected = BTreeSet::new();
        let mut queue = VecDeque::new();
        for node in direct_nodes {
            if self.all_nodes.contains(node) && affected.insert(node.to_string()) {
                queue.push_back(node.to_string());
            }
        }
        while let Some(current) = queue.pop_front() {
            if let Some(dependents) = self.reverse_adj.get(&current) {
                for dependent in dependents {
                    if affected.insert(dependent.clone()) {
                        queue.push_back(dependent.clone());
                    }
                }
            }
        }
        affected
    }
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct PullRequestContext<'a> {
    pub open: bool,
    pub draft: bool,
    pub title: &'a str,
    pub checks_present: bool,
    pub ci_green: bool,
    pub approvals: u32,
    pub required_approvals: u32,
    pub threads_resolved: bool,
    pub auto_merge_intent: bool,
    pub labels: &'a [&'a str],
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct GateDecision {
    pub allowed: bool,
    pub reason: &'static str,
}

pub fn evaluate_can_queue(pr: &PullRequestContext<'_>) -> GateDecision {
    if !pr.open { return GateDecision { allowed: false, reason: "not_open" }; }
    if pr.draft { return GateDecision { allowed: false, reason: "draft" }; }
    if !pr.checks_present { return GateDecision { allowed: false, reason: "missing_checks" }; }
    if !pr.ci_green { return GateDecision { allowed: false, reason: "checks_not_green" }; }
    if !pr.threads_resolved { return GateDecision { allowed: false, reason: "threads_unresolved" }; }
    if pr.approvals < pr.required_approvals.max(1) {
        return GateDecision { allowed: false, reason: "approval_required" };
    }
    if !pr.auto_merge_intent { return GateDecision { allowed: false, reason: "missing_intent" }; }
    if pr.labels.iter().any(|label| {
        matches!(label.to_ascii_lowercase().as_str(),
            "do-not-merge" | "wip" | "hold" | "security-review-pending")
    }) {
        return GateDecision { allowed: false, reason: "blocking_label" };
    }
    if !is_conventional_title(pr.title) {
        return GateDecision { allowed: false, reason: "invalid_title" };
    }
    GateDecision { allowed: true, reason: "eligible" }
}

fn is_conventional_title(title: &str) -> bool {
    let Some((header, description)) = title.split_once(':') else { return false; };
    if description.trim().is_empty() || title.trim() != title { return false; }
    let header = header.strip_suffix('!').unwrap_or(header);
    let kind = header.split_once('(').map_or(header, |(kind, scope)| {
        if scope.ends_with(')') && scope.len() > 1 { kind } else { "" }
    });
    matches!(kind, "feat" | "fix" | "chore" | "perf" | "refactor" | "test" | "docs" | "ci" | "revert")
}

#[cfg(test)]
mod tests {
    use super::*;

    fn eligible() -> PullRequestContext<'static> {
        PullRequestContext {
            open: true, draft: false, title: "feat(queue): safe gate",
            checks_present: true, ci_green: true, approvals: 1, required_approvals: 1,
            threads_resolved: true, auto_merge_intent: true, labels: &[],
        }
    }

    #[test]
    fn graph_closure_and_global_trigger() {
        let mut graph = DependencyGraph::new();
        graph.add_dependency("Ivan-VHS/DAK", "Ivan-VHS/Reaper");
        graph.add_dependency("Ivan-VHS/SAM", "Ivan-VHS/DAK");
        let affected = graph.compute_affected(["Ivan-VHS/Reaper"], false);
        assert!(affected.contains("Ivan-VHS/SAM"));
        assert_eq!(graph.compute_affected(["unknown"], true).len(), 3);
    }

    #[test]
    fn queue_gate_accepts_only_complete_green_context() {
        let pr = eligible();
        assert!(evaluate_can_queue(&pr).allowed);
        let mut unsafe_pr = eligible();
        unsafe_pr.ci_green = false;
        assert_eq!(evaluate_can_queue(&unsafe_pr).reason, "checks_not_green");
        unsafe_pr = eligible();
        unsafe_pr.labels = &["WIP"];
        assert_eq!(evaluate_can_queue(&unsafe_pr).reason, "blocking_label");
        unsafe_pr = eligible();
        unsafe_pr.approvals = 0;
        assert_eq!(evaluate_can_queue(&unsafe_pr).reason, "approval_required");
    }
}
