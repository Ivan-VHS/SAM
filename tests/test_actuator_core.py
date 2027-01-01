from __future__ import annotations
import json
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from sam.actuator.ledger import append_event, read_events, verify_event_ledger
from sam.actuator.models import ClearanceLevel, forge_execution_context
from sam.actuator.policy import adjudicate_merge_readiness, compute_impact_graph, probe_architectural_conformance
from sam.actuator.security import seal_artifact_chain, verify_artifact_seal
from sam.actuator.service import build_overview

HEAD = "a" * 40
BASE = "b" * 40

def payload() -> dict:
    return {"pull_request": {"head": {"sha": HEAD, "ref": "feature/actuator"},
                             "base": {"sha": BASE, "ref": "main"}},
            "sender": {"login": "maintainer"}}

class ExecutionContextTests(unittest.TestCase):
    def test_unverified_webhook_is_untrusted_and_sealed(self) -> None:
        result = forge_execution_context(payload(), now=datetime(2026, 1, 1, tzinfo=timezone.utc))
        self.assertTrue(result.ok)
        self.assertEqual(result.value.clearance_level, ClearanceLevel.UNTRUSTED)
        self.assertTrue(result.value.verify_integrity().ok)

    def test_verified_release_signer_requires_explicit_permission_evidence(self) -> None:
        result = forge_execution_context(payload(), verified_signature=True, actor_permissions={"release_signer": True})
        self.assertEqual(result.value.clearance_level, ClearanceLevel.RELEASE_SIGNER)

    def test_invalid_commit_is_rejected_without_exception(self) -> None:
        data = payload()
        data["pull_request"]["head"]["sha"] = "abc"
        result = forge_execution_context(data)
        self.assertFalse(result.ok)
        self.assertEqual(result.code, "INVALID_COMMIT_REF")

class ArtifactSealTests(unittest.TestCase):
    def test_seal_roundtrip_and_tamper_detection(self) -> None:
        context = forge_execution_context(payload(), verified_signature=True).value
        with tempfile.TemporaryDirectory() as directory:
            artifact = Path(directory) / "release.bin"
            artifact.write_bytes(b"trusted-build")
            sealed = seal_artifact_chain(artifact, context, signing_key=b"k" * 32)
            self.assertTrue(sealed.ok, sealed.details)
            verified = verify_artifact_seal(artifact, signing_key=b"k" * 32, expected_chain_id=context.chain_id)
            self.assertTrue(verified.ok, verified.details)
            artifact.write_bytes(b"tampered")
            self.assertEqual(verify_artifact_seal(artifact, signing_key=b"k" * 32).code, "ARTIFACT_CONTENT_MISMATCH")

    def test_missing_key_fails_closed(self) -> None:
        context = forge_execution_context(payload(), verified_signature=True).value
        with tempfile.TemporaryDirectory() as directory:
            artifact = Path(directory) / "release.bin"
            artifact.write_bytes(b"binary")
            self.assertEqual(seal_artifact_chain(artifact, context, signing_key=b"short").code, "SIGNING_KEY_UNAVAILABLE")

class EventLedgerTests(unittest.TestCase):
    def test_hash_chained_events_roundtrip(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "events.jsonl"
            self.assertTrue(append_event(path, "CONTEXT_FORGED", {"chain": "abc"}).ok)
            self.assertTrue(append_event(path, "PROBE_PASSED", {"probe": "architecture"}).ok)
            self.assertEqual(verify_event_ledger(path).value["count"], 2)
            self.assertEqual(len(read_events(path, 1).value), 1)

    def test_tampering_breaks_the_chain(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "events.jsonl"
            append_event(path, "PROBE_PASSED", {"probe": "arch"})
            record = json.loads(path.read_text(encoding="utf-8"))
            record["payload"]["probe"] = "modified"
            path.write_text(json.dumps(record) + "\n", encoding="utf-8")
            self.assertEqual(verify_event_ledger(path).code, "LEDGER_CHAIN_BROKEN")

class PolicyTests(unittest.TestCase):
    def test_merge_readiness_denies_unknown_and_failed_evidence(self) -> None:
        self.assertEqual(adjudicate_merge_readiness({"tests": True})["reason_code"], "EVIDENCE_MISSING")
        failed = adjudicate_merge_readiness({"architecture": True, "tests": False, "security": True,
                                             "artifact_integrity": True, "reviews": True})
        self.assertEqual(failed["reason_code"], "GATE_FAILED")

    def test_merge_readiness_rejects_non_boolean_gate_values(self) -> None:
        result = adjudicate_merge_readiness({
            "architecture": True, "tests": "passed", "security": True,
            "artifact_integrity": True, "reviews": True,
        })
        self.assertEqual(result["reason_code"], "EVIDENCE_INVALID")

    def test_impact_graph_keeps_sanity_and_seal_and_falls_back(self) -> None:
        plan = compute_impact_graph(["docs/new.md", "control-center/app.js"],
                                    {"control-center/**": ["control-center-contract"]})
        self.assertIn("sanity", plan["targets"])
        self.assertIn("artifact-seal", plan["targets"])
        self.assertIn("full-suite", plan["targets"])
        self.assertTrue(plan["full_verification"])

    def test_impact_graph_fails_closed_for_noncanonical_paths(self) -> None:
        targets = {"sam/**": ["sam-contract"]}
        for unsafe_path in ("../sam/actuator/policy.py", "/tmp/policy.py", r"C:\\work\\policy.py", "sam/../secrets.env"):
            with self.subTest(path=unsafe_path):
                plan = compute_impact_graph([unsafe_path], targets)
                self.assertTrue(plan["full_verification"])
                self.assertIn("full-suite", plan["targets"])
                self.assertIn(unsafe_path, plan["unmapped_files"])

    def test_impact_graph_maps_canonical_paths_without_forcing_full_suite(self) -> None:
        plan = compute_impact_graph(
            ["sam/actuator/policy.py"],
            {"sam/**": ["sam-contract"]},
        )
        self.assertFalse(plan["full_verification"])
        self.assertIn("sam-contract", plan["targets"])
        self.assertNotIn("full-suite", plan["targets"])

    def test_architecture_probe_detects_forbidden_include(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / ".actuator").mkdir()
            (root / "src/gui").mkdir(parents=True)
            (root / "src/dsp").mkdir(parents=True)
            (root / "src/gui/window.cpp").write_text('#include "../dsp/filter.hpp"\n', encoding="utf-8")
            (root / "src/dsp/filter.hpp").write_text("#pragma once\n", encoding="utf-8")
            (root / ".actuator/architecture.toml").write_text(
                '[[rules]]\nname="GUI_ISOLATION"\nfrom=["src/gui/**"]\nto_not=["src/dsp/**"]\nexceptions=[]\n',
                encoding="utf-8")
            result = probe_architectural_conformance(root)
            self.assertTrue(result.ok)
            self.assertEqual(result.value["violation_count"], 1)


    def test_architecture_probe_reports_violations_in_stable_order(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / ".actuator").mkdir()
            (root / "src/gui").mkdir(parents=True)
            (root / "src/dsp").mkdir(parents=True)

            # Create files in reverse lexical order to prove that report order
            # does not depend on directory creation or filesystem enumeration.
            (root / "src/gui/z_window.cpp").write_text(
                '#include "../dsp/z_filter.hpp"\n#include "../dsp/a_filter.hpp"\n',
                encoding="utf-8",
            )
            (root / "src/gui/a_window.cpp").write_text(
                '#include "../dsp/m_filter.hpp"\n',
                encoding="utf-8",
            )
            (root / ".actuator/architecture.toml").write_text(
                '[[rules]]\nname="GUI_ISOLATION"\nfrom=["src/gui/**"]\n'
                'to_not=["src/dsp/**"]\nexceptions=[]\n',
                encoding="utf-8",
            )

            result = probe_architectural_conformance(root)
            self.assertTrue(result.ok)
            violations = result.value["violations"]
            self.assertEqual(
                [(item["file"], item["dependency"]) for item in violations],
                [
                    ("src/gui/a_window.cpp", "src/dsp/m_filter.hpp"),
                    ("src/gui/z_window.cpp", "src/dsp/a_filter.hpp"),
                    ("src/gui/z_window.cpp", "src/dsp/z_filter.hpp"),
                ],
            )

    def test_architecture_probe_rejects_a_missing_repository_root(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            missing = Path(directory) / "not-a-repository"
            result = probe_architectural_conformance(missing)
            self.assertFalse(result.ok)
            self.assertEqual(result.code, "REPO_ROOT_INVALID")

    def test_overview_reports_existing_core_not_fake_github_connection(self) -> None:
        overview = build_overview(Path(__file__).resolve().parents[1])
        self.assertEqual(overview["mode"], "LOCAL_READ_ONLY")
        self.assertFalse(overview["remote_write_enabled"])
        self.assertTrue(any(item["id"] == "github-write-adapter" for item in overview["modules"]))

if __name__ == "__main__":
    unittest.main()
