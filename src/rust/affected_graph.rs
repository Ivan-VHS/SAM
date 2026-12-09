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
        self.reverse_adj.entry(dependency.to_string()).or_default().push(dependent.to_string());
    }

    pub fn compute_affected<'a>(&self, direct_nodes: impl IntoIterator<Item = &'a str>, global_trigger: bool) -> BTreeSet<String> {
        if global_trigger { return self.all_nodes.clone(); }
        let mut affected = BTreeSet::new();
        let mut queue = VecDeque::new();
        for n in direct_nodes {
            if self.all_nodes.contains(n) && affected.insert(n.to_string()) {
                queue.push_back(n.to_string());
            }
        }
        while let Some(cur) = queue.pop_front() {
            if let Some(deps) = self.reverse_adj.get(&cur) {
                for d in deps {
                    if affected.insert(d.clone()) { queue.push_back(d.clone()); }
                }
            }
        }
        affected
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn graph_v10_closure() {
        let mut g = DependencyGraph::new();
        g.add_dependency("Ivan-VHS/DuckOS", "Ivan-VHS/Reaper");
        let aff = g.compute_affected(["Ivan-VHS/Reaper"], false);
        assert!(aff.contains("Ivan-VHS/DuckOS"));
    }
}
