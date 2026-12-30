from __future__ import annotations

import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


class MergeGateContractTests(unittest.TestCase):
    def test_merge_gate_fails_closed_and_disables_force_push(self) -> None:
        contract = json.loads((ROOT / "contracts" / "merge_gate.v1.json").read_text(encoding="utf-8"))
        permissions = contract["repository_permissions"]
        force_push = contract["force_push"]
        requirements = contract["queue_requirements"]

        self.assertFalse(permissions["force_push_enabled"])
        self.assertFalse(force_push["permitted"])
        self.assertFalse(force_push["performed_by_sam"])
        self.assertTrue(requirements["fail_closed_on_missing_evidence"])
        self.assertTrue(requirements["checks_present"])
        self.assertTrue(requirements["checks_green"])
        self.assertTrue(requirements["threads_resolved"])
        self.assertTrue(requirements["auto_merge_intent"])
        self.assertGreaterEqual(requirements["minimum_approvals"], 1)


if __name__ == "__main__":
    unittest.main()
