from __future__ import annotations

import copy
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

from omni_repo_dispatch import render_issue_body, validate_plan  # noqa: E402
from portfolio_fabric import load_json  # noqa: E402


class OmniRepoDispatchTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.portfolio = load_json(ROOT / "portfolio-integration-map.v1.json")
        cls.fleet = load_json(ROOT / ".github" / "federation-repos.json")
        cls.plan = {
            "schema": "ivhs.omni-repo-task-plan.v1",
            "program": "OmniRepo",
            "version": "1.0.0",
            "task_id": "dispatch-test-001",
            "portfolio_count": 13,
            "participation_required": True,
            "exclusion_outcomes_forbidden": ["not_applicable", "skip", "out_of_scope"],
            "task": {
                "title": "Test a portfolio-wide engineering task",
                "summary": "Exercise the complete 13-repository task fan-out.",
                "acceptance_criteria": ["Each repository publishes a local implementation and evidence."],
            },
            "work_packages": [],
        }
        for repository in cls.portfolio["repositories"]:
            cls.plan["work_packages"].append({
                "schema": "ivhs.omni-repo-task-package.v1",
                "task_id": cls.plan["task_id"],
                "repository": repository["repository"],
                "portfolio_count": 13,
                "role": f"Native workstream for {repository['repository']}",
                "task_translation": f"Translate the task into the owned workstream of {repository['repository']}.",
                "owned_capabilities": ["native capability", "integration contract"],
                "deliverables": [
                    "project-native implementation",
                    "versioned integration contract",
                    "automated verification",
                    "completion evidence",
                    "documentation update",
                ],
                "task": copy.deepcopy(cls.plan["task"]),
            })

    def test_complete_plan_covers_all_thirteen_repositories(self) -> None:
        self.assertEqual(validate_plan(self.plan, self.portfolio, self.fleet), [])

    def test_missing_repository_is_rejected(self) -> None:
        plan = copy.deepcopy(self.plan)
        plan["work_packages"].pop()
        self.assertTrue(any("13 work packages" in error or "does not include every" in error
                            for error in validate_plan(plan, self.portfolio, self.fleet)))

    def test_duplicate_package_is_rejected(self) -> None:
        plan = copy.deepcopy(self.plan)
        plan["work_packages"][-1] = copy.deepcopy(plan["work_packages"][0])
        self.assertTrue(any("duplicate work package" in error
                            for error in validate_plan(plan, self.portfolio, self.fleet)))

    def test_task_dispatch_cannot_be_disabled(self) -> None:
        fleet = copy.deepcopy(self.fleet)
        fleet["repositories"][0]["task_dispatch_enabled"] = False
        self.assertTrue(any("task dispatch is not enabled" in error
                            for error in validate_plan(self.plan, self.portfolio, fleet)))

    def test_exclusion_outcomes_are_forbidden(self) -> None:
        plan = copy.deepcopy(self.plan)
        plan["exclusion_outcomes_forbidden"] = ["skip"]
        self.assertTrue(any("must forbid not_applicable" in error
                            for error in validate_plan(plan, self.portfolio, self.fleet)))

    def test_auto_merge_deferral_does_not_block_task_dispatch(self) -> None:
        fleet = copy.deepcopy(self.fleet)
        for item in fleet["repositories"]:
            if item["repo"].endswith("/HopeYouRise"):
                item["enabled"] = False
        self.assertEqual(validate_plan(self.plan, self.portfolio, fleet), [])

    def test_issue_body_has_machine_package_and_pull_request_marker(self) -> None:
        body = render_issue_body(self.plan["work_packages"][0])
        self.assertIn("<!-- omni-repo-task:dispatch-test-001 -->", body)
        self.assertIn("<!-- omni-repo-task:start -->", body)
        self.assertIn("<!-- omni-repo-task:end -->", body)
        self.assertIn('"portfolio_count": 13', body)
        self.assertIn("not_applicable", body)

    def test_work_packages_match_the_shared_task(self) -> None:
        plan = copy.deepcopy(self.plan)
        plan["work_packages"][0]["task"]["summary"] = "Changed locally"
        self.assertTrue(any("must match the shared task" in error
                            for error in validate_plan(plan, self.portfolio, self.fleet)))


if __name__ == "__main__":
    unittest.main()
