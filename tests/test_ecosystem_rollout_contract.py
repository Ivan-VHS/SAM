from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

from validate_ecosystem_rollout import read_json, validate_data, validate_repository


class EcosystemRolloutContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.contract = read_json(ROOT / "contracts" / "ecosystem_rollout.v1.json")
        cls.fleet = read_json(ROOT / ".github" / "federation-repos.json")

    def test_repository_contract_and_schema_are_valid(self) -> None:
        self.assertEqual(validate_repository(ROOT), [])

    def test_direct_main_writes_are_rejected(self) -> None:
        contract = json.loads(json.dumps(self.contract))
        contract["commit_policy"]["direct_default_branch_writes"] = True
        errors = validate_data(contract, self.fleet)
        self.assertTrue(any("direct_default_branch_writes" in item for item in errors))

    def test_force_push_is_rejected(self) -> None:
        contract = json.loads(json.dumps(self.contract))
        contract["commit_policy"]["force_push"] = True
        errors = validate_data(contract, self.fleet)
        self.assertTrue(any("force_push" in item for item in errors))

    def test_zero_human_approvals_are_rejected(self) -> None:
        contract = json.loads(json.dumps(self.contract))
        contract["pull_request_gate"]["minimum_human_approvals"] = 0
        errors = validate_data(contract, self.fleet)
        self.assertTrue(any("minimum_human_approvals" in item for item in errors))

    def test_rollout_ring_reordering_is_rejected(self) -> None:
        contract = json.loads(json.dumps(self.contract))
        contract["rollout_rings"].reverse()
        errors = validate_data(contract, self.fleet)
        self.assertTrue(any("rollout_rings" in item for item in errors))

    def test_duplicate_fleet_repository_is_rejected(self) -> None:
        fleet = json.loads(json.dumps(self.fleet))
        fleet["repositories"].append(json.loads(json.dumps(fleet["repositories"][0])))
        errors = validate_data(self.contract, fleet)
        self.assertTrue(any("duplicate repository" in item for item in errors))

    def test_missing_check_state_is_not_accepted(self) -> None:
        contract = json.loads(json.dumps(self.contract))
        contract["pull_request_gate"]["fail_closed_conclusions"].remove("missing")
        errors = validate_data(contract, self.fleet)
        self.assertTrue(any("fail_closed_conclusions" in item for item in errors))


if __name__ == "__main__":
    unittest.main()
