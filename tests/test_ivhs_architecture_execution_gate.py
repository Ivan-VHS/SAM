from __future__ import annotations

import unittest

from scripts.ivhs_architecture_execution_gate import (
    duplicate_source_owners,
    find_dependency_cycles,
    validate_binding,
)


class ArchitectureExecutionGateTests(unittest.TestCase):
    def test_acyclic_module_graph_passes(self) -> None:
        modules = [
            {"id": "domain", "depends_on": []},
            {"id": "application", "depends_on": ["domain"]},
            {"id": "adapter", "depends_on": ["application"]},
        ]
        self.assertEqual(find_dependency_cycles(modules), [])

    def test_dependency_cycle_is_reported(self) -> None:
        modules = [
            {"id": "alpha", "depends_on": ["beta"]},
            {"id": "beta", "depends_on": ["gamma"]},
            {"id": "gamma", "depends_on": ["alpha"]},
        ]
        cycles = find_dependency_cycles(modules)
        self.assertEqual(len(cycles), 1)
        self.assertEqual(cycles[0][0], cycles[0][-1])

    def test_duplicate_source_owners_are_reported(self) -> None:
        modules = [
            {"id": "parser", "sources": ["src/parser.c"]},
            {"id": "frontend", "sources": ["src/parser.c"]},
        ]
        self.assertEqual(duplicate_source_owners(modules), {"src/parser.c": ["frontend", "parser"]})

    def test_aggregate_target_does_not_count_as_second_owner(self) -> None:
        modules = [
            {"id": "parser", "sources": ["src/parser.c"]},
            {"id": "core-aggregate", "target": "app_core", "sources": ["src/parser.c"]},
        ]
        self.assertEqual(duplicate_source_owners(modules), {})

    def test_binding_requires_composition_and_migration_contract(self) -> None:
        binding = {
            "schema": "ivhs.monolith-binding.v1",
            "repository": "example/product",
            "architecture_style": "modular-monolith",
            "canonical_capabilities": ["product-core"],
            "module_model": {
                "composition_root": "Application composition root",
                "dependency_rule": "Dependencies point inward",
            },
            "migration_gates": ["tests-before-retirement"],
        }
        self.assertEqual(validate_binding(binding), [])

    def test_binding_rejects_duplicate_capabilities(self) -> None:
        binding = {
            "schema": "ivhs.monolith-binding.v1",
            "repository": "example/product",
            "architecture_style": "modular-monolith",
            "canonical_capabilities": ["core", "core"],
            "module_model": {
                "composition_root": "Application composition root",
                "dependency_rule": "Dependencies point inward",
            },
            "migration_gates": ["tests-before-retirement"],
        }
        self.assertTrue(any("duplicates" in error for error in validate_binding(binding)))


if __name__ == "__main__":
    unittest.main()
