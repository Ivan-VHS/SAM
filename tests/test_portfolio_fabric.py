from __future__ import annotations

import copy
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

from portfolio_fabric import load_json, validate  # noqa: E402


REPOSITORIES = [
    ("dak", "DAK", "operating-system"),
    ("reaper", "Reaper", "language-and-toolchain"),
    ("pytyliki", "Pytyliki", "processor-systems"),
    ("oplague", "OPlague", "device-and-driver-evidence"),
    ("ventusample", "VentuSample", "audio-and-dsp"),
    ("kaskad", "Kaskad", "mathematical-research"),
    ("sam", "SAM", "repository-delivery-control"),
    ("potreby", "Potreby", "fighting-game"),
    ("dind", "DIND", "video-animation-production"),
    ("noi", "Noi", "media-review-and-look-development"),
    ("kungen", "Kungen", "martial-arts-curriculum"),
    ("builder-upt", "Builder-UPT", "project-build-planning-and-packaging"),
    ("hopeyourise", "HopeYouRise", "portfolio-incubation-and-acceptance-evidence"),
]


def valid_documents() -> tuple[dict, dict]:
    repositories = [
        {
            "id": repo_id,
            "repository": f"Ivan-VHS/{name}",
            "domain": domain,
            "role": f"Owner for {domain}.",
            "owns": [f"{domain} source of truth"],
        }
        for repo_id, name, domain in REPOSITORIES
    ]
    portfolio = {
        "schema": "ivhs.portfolio-integration-map.v1",
        "version": 1,
        "control_plane": "Ivan-VHS/SAM",
        "inventory_basis": {"owner": "Ivan-VHS", "visible_repository_count": 13},
        "repositories": repositories,
        "consolidation_families": [
            {"id": "hardware-workbench", "members": ["pytyliki", "oplague"], "target": "Hardware workbench", "ownership_rule": "Single owners."},
            {"id": "creative-media-studio", "members": ["dind", "noi", "ventusample", "reaper"], "target": "Creative studio", "ownership_rule": "Single owners."},
            {"id": "engineering-and-delivery", "members": ["reaper", "builder-upt", "sam", "dak"], "target": "Delivery fabric", "ownership_rule": "Single owners."},
            {"id": "combat-and-instruction", "members": ["potreby", "kungen"], "target": "Combat and instruction", "ownership_rule": "Potreby uses exactly eight planned slots per fighter: Hand, Foot and Guard; Kungen owns curriculum."},
            {"id": "mathematical-research", "members": ["kaskad"], "target": "Research", "ownership_rule": "Keep research independent."},
            {"id": "portfolio-incubation", "members": ["hopeyourise"], "target": "Acceptance evidence", "ownership_rule": "Produce non-duplicating adapters and fixtures."},
        ],
        "integrations": [
            {"from": "sam", "to": "dak", "capability": "delivery evidence", "status": "specified", "runtime_connected": False},
            {"from": "sam", "to": "portfolio", "capability": "portfolio control", "status": "control_plane_owner", "runtime_connected": False},
        ],
        "shared_build_system": {
            "expected_name": "Build-Apt",
            "status": "not_visible_in_connected_github_repository_inventory",
        },
        "invariants": ["VentuSample is the only audio/DSP owner in the portfolio."],
    }
    enabled = {"DAK", "Reaper", "Pytyliki", "OPlague", "VentuSample", "Kaskad", "SAM", "Kungen"}
    fleet = {
        "schema_version": 1,
        "merge_method": "squash",
        "automerge_label": "automerge",
        "repositories": [
            {"repo": f"Ivan-VHS/{name}", "enabled": name in enabled, "task_dispatch_enabled": True, "base_branches": ["main"]}
            for _, name, _ in REPOSITORIES
        ],
    }
    return portfolio, fleet


class PortfolioFabricTests(unittest.TestCase):
    @unittest.skipUnless(
        (ROOT / "portfolio-integration-map.v1.json").is_file()
        and (ROOT / ".github" / "federation-repos.json").is_file(),
        "repository manifests are available in the GitHub checkout",
    )
    def test_current_repository_manifests_are_conformant(self) -> None:
        portfolio = load_json(ROOT / "portfolio-integration-map.v1.json")
        fleet = load_json(ROOT / ".github" / "federation-repos.json")
        self.assertEqual(validate(portfolio, fleet), [])

    def test_valid_thirteen_repository_fabric_passes(self) -> None:
        portfolio, fleet = valid_documents()
        self.assertEqual(validate(portfolio, fleet), [])

    def test_stale_fleet_repository_fails_closed(self) -> None:
        portfolio, fleet = valid_documents()
        fleet["repositories"][0]["repo"] = "Ivan-VHS/OldRepo"
        errors = validate(portfolio, fleet)
        self.assertTrue(any("absent from portfolio map" in item for item in errors))
        self.assertTrue(any("missing from fleet registry" in item for item in errors))

    def test_missing_fleet_entry_fails(self) -> None:
        portfolio, fleet = valid_documents()
        fleet["repositories"].pop()
        self.assertTrue(any("missing from fleet registry" in item for item in validate(portfolio, fleet)))

    def test_duplicate_repository_identity_fails(self) -> None:
        portfolio, fleet = valid_documents()
        portfolio["repositories"].append(copy.deepcopy(portfolio["repositories"][0]))
        portfolio["inventory_basis"]["visible_repository_count"] += 1
        errors = validate(portfolio, fleet)
        self.assertTrue(any("duplicate repository id" in item for item in errors))
        self.assertTrue(any("duplicate repository name" in item for item in errors))

    def test_unknown_integration_endpoint_fails(self) -> None:
        portfolio, fleet = valid_documents()
        portfolio["integrations"][0]["to"] = "ghost"
        self.assertTrue(any("unknown repository: ghost" in item for item in validate(portfolio, fleet)))

    def test_runtime_connection_must_be_explicit(self) -> None:
        portfolio, fleet = valid_documents()
        portfolio["integrations"][0]["runtime_connected"] = "yes"
        self.assertTrue(any("runtime_connected must be an explicit boolean" in item for item in validate(portfolio, fleet)))

    def test_build_apt_cannot_be_relabelled_as_builder_upt(self) -> None:
        portfolio, fleet = valid_documents()
        portfolio["shared_build_system"]["expected_name"] = "Builder-UPT"
        self.assertTrue(any("identity must remain exactly Build-Apt" in item for item in validate(portfolio, fleet)))

    def test_combat_contract_cannot_be_weakened(self) -> None:
        portfolio, fleet = valid_documents()
        portfolio["consolidation_families"][3]["ownership_rule"] = "A real-time fighting game."
        self.assertTrue(any("exactly eight Hand/Foot/Guard slots" in item for item in validate(portfolio, fleet)))

    def test_unqualified_repositories_stay_disabled(self) -> None:
        portfolio, fleet = valid_documents()
        by_name = {item["repo"].split("/", 1)[1]: item for item in fleet["repositories"]}
        for name in ("Potreby", "DIND", "Noi", "Builder-UPT", "HopeYouRise"):
            self.assertFalse(by_name[name]["enabled"])
        self.assertEqual(validate(portfolio, fleet), [])

    def test_every_repository_is_enabled_for_task_dispatch(self) -> None:
        portfolio, fleet = valid_documents()
        self.assertEqual(len(fleet["repositories"]), 13)
        self.assertTrue(all(item["task_dispatch_enabled"] for item in fleet["repositories"]))

    def test_task_dispatch_cannot_be_disabled_even_when_auto_merge_is_deferred(self) -> None:
        portfolio, fleet = valid_documents()
        fleet["repositories"][-1]["enabled"] = False
        fleet["repositories"][-1]["task_dispatch_enabled"] = False
        errors = validate(portfolio, fleet)
        self.assertTrue(any("task_dispatch_enabled must be true" in item for item in errors))


if __name__ == "__main__":
    unittest.main()
