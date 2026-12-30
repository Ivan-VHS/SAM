from __future__ import annotations
import copy
import importlib.util
import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("portfolio_validator", ROOT / "tools" / "validate_ecosystem_portfolio.py")
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)

class PortfolioTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.portfolio = MODULE.load(ROOT / ".architecture/ecosystem-portfolio.v2.json")
        cls.declarations = MODULE.load(ROOT / "nextgen-rollout-2026-12-19/ecosystem/registry.v1.json")
        cls.fleet = MODULE.load(ROOT / ".github/federation-repos.json")

    def mutate(self):
        return copy.deepcopy(self.portfolio), copy.deepcopy(self.declarations), copy.deepcopy(self.fleet)

    def test_repository_contract_passes(self):
        self.assertEqual(MODULE.validate_repository(ROOT), [])

    def test_duplicate_component_is_rejected(self):
        p,d,f = self.mutate()
        p["components"].append(copy.deepcopy(p["components"][0]))
        self.assertTrue(any("duplicate component id" in e for e in MODULE.validate_data(p,d,f)))

    def test_missing_flow_is_rejected(self):
        p,d,f = self.mutate()
        p["flows"].pop()
        self.assertTrue(any("graph is incomplete" in e for e in MODULE.validate_data(p,d,f)))

    def test_undeclared_flow_is_rejected(self):
        p,d,f = self.mutate()
        p["flows"][0]["contract"] = "org.ivanvhs.unknown/1.0"
        self.assertTrue(any("undeclared flow" in e for e in MODULE.validate_data(p,d,f)))

    def test_duplicate_flow_is_rejected(self):
        p,d,f = self.mutate()
        p["flows"].append(copy.deepcopy(p["flows"][0]))
        self.assertTrue(any("duplicate producer-consumer" in e for e in MODULE.validate_data(p,d,f)))

    def test_provider_declaration_drift_is_rejected(self):
        p,d,f = self.mutate()
        p["components"][0]["provides"].append("org.ivanvhs.invalid/1.0")
        self.assertTrue(any("provides differs" in e for e in MODULE.validate_data(p,d,f)))

    def test_wildcard_contract_version_is_rejected(self):
        p,d,f = self.mutate()
        p["components"][0]["provides"][0] = "org.ivanvhs.invalid/*"
        d["projects"][0]["provides"][0] = "org.ivanvhs.invalid/*"
        self.assertTrue(any("exact major.minor pin" in e for e in MODULE.validate_data(p,d,f)))

    def test_available_repo_cannot_be_disabled(self):
        p,d,f = self.mutate()
        f["repositories"][0]["enabled"] = False
        self.assertTrue(any("enabled state" in e for e in MODULE.validate_data(p,d,f)))

    def test_unavailable_repo_must_be_disabled(self):
        p,d,f = self.mutate()
        row = next(x for x in f["repositories"] if x["repo"].endswith("/Ynifed"))
        row["enabled"] = True
        self.assertTrue(any("enabled state" in e for e in MODULE.validate_data(p,d,f)))

    def test_implemented_requires_immutable_source_evidence(self):
        p,d,f = self.mutate()
        p["flows"][0]["status"] = "IMPLEMENTED"
        self.assertTrue(any("implementation status requires" in e for e in MODULE.validate_data(p,d,f)))

    def test_verified_requires_matching_ci_evidence(self):
        p,d,f = self.mutate()
        flow = p["flows"][0]
        flow.update(status="VERIFIED", implementation_evidence=[{"path":"src/adapter.c","blob_sha":"a"*40}],
                    test_evidence={"result":"PASS","command":"test adapter","head_sha":"b"*40},
                    verification_evidence={"conclusion":"success","run_url":"https://github.com/example/run/1","artifact_sha256":"c"*64,"head_sha":"d"*40})
        self.assertTrue(any("matching artifact/head evidence" in e for e in MODULE.validate_data(p,d,f)))

if __name__ == "__main__":
    unittest.main()
