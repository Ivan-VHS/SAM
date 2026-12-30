from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from sam.admin import (
    AdminError, CLEANUP_CONFIRMATION, cleanup_generated, list_resources,
    retire_resource, validate_registry,
)

ROOT = Path(__file__).resolve().parents[1]


class AdminTests(unittest.TestCase):
    def test_managed_registry_validates(self) -> None:
        report = validate_registry(ROOT)
        self.assertTrue(report["valid"], report["errors"])
        self.assertEqual(report["checks"], 3)
        self.assertEqual(report["cli_tools"], 4)

    def test_external_check_cannot_be_retired(self) -> None:
        with self.assertRaises(AdminError):
            retire_resource(ROOT, "checks", "sam-reaper-adoption", "retire external check")

    def test_retirement_is_dry_run_until_exact_confirmation(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "contracts").mkdir()
            (root / "workflow.yml").write_text("name: test\n", encoding="utf-8")
            (root / "cli.py").write_text("print('ok')\n", encoding="utf-8")
            registry = {
                "schema": "sam.managed-operations.v1", "version": 1,
                "checks": [{"id": "obsolete-check", "workflow": "workflow.yml", "state": "active"}],
                "cli_tools": [{"id": "obsolete-cli", "entry": "cli.py", "state": "active"}],
                "audit_log": [],
            }
            (root / "contracts" / "managed_ops.v1.json").write_text(json.dumps(registry), encoding="utf-8")
            preview = retire_resource(root, "checks", "obsolete-check", "retiring old check")
            self.assertFalse(preview["changed"])
            self.assertEqual(list_resources(root, "checks")[0]["state"], "active")
            with self.assertRaises(AdminError):
                retire_resource(root, "checks", "obsolete-check", "retiring old check", apply=True, confirmation="wrong")
            result = retire_resource(root, "checks", "obsolete-check", "retiring old check", apply=True, confirmation="obsolete-check")
            self.assertTrue(result["changed"])
            updated = json.loads((root / "contracts" / "managed_ops.v1.json").read_text(encoding="utf-8"))
            self.assertEqual(updated["checks"][0]["state"], "retired")
            self.assertEqual(len(updated["audit_log"]), 1)

    def test_cleanup_dry_run_and_apply_are_allow_listed(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            cache = root / ".sam-cache"
            cache.mkdir()
            cached = cache / "artifact.bin"
            cached.write_bytes(b"cache")
            protected = root / ".github" / "workflows"
            protected.mkdir(parents=True)
            workflow = protected / "do-not-delete.yml"
            workflow.write_text("name: protected\n", encoding="utf-8")
            preview = cleanup_generated(root)
            self.assertFalse(preview["applied"])
            self.assertTrue(cached.exists())
            with self.assertRaises(AdminError):
                cleanup_generated(root, apply=True, confirmation="no")
            applied = cleanup_generated(root, apply=True, confirmation=CLEANUP_CONFIRMATION)
            self.assertTrue(applied["applied"])
            self.assertEqual(applied["removed_count"], 1)
            self.assertFalse(cached.exists())
            self.assertTrue(workflow.exists())

    def test_cleanup_does_not_follow_symlinks(self) -> None:
        with tempfile.TemporaryDirectory() as temp, tempfile.TemporaryDirectory() as outside:
            root = Path(temp)
            outside_file = Path(outside) / "keep.txt"
            outside_file.write_text("keep", encoding="utf-8")
            cache = root / ".sam-cache"
            cache.mkdir()
            (cache / "external-link").symlink_to(outside_file)
            result = cleanup_generated(root)
            self.assertEqual(result["candidate_count"], 0)
            self.assertTrue(outside_file.exists())
            self.assertTrue(result["skipped"])


if __name__ == "__main__":
    unittest.main()
