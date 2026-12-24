from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import install


class StandaloneInstallerTests(unittest.TestCase):
    def test_workflow_is_sha_pinned_and_read_only(self) -> None:
        sha = "a" * 64
        workflow = install.render_workflow("Ivan-VHS/SAM", sha)
        self.assertIn(
            f"Ivan-VHS/SAM/.github/workflows/reusable-ecosystem-contract.yml@{sha}",
            workflow
        )
        self.assertIn(f"control-plane-ref: {sha}", workflow)
        self.assertIn("contents: read", workflow)
        self.assertNotIn("secrets:", workflow)

    def test_rejects_short_or_non_hex_ref(self) -> None:
        for value in ("main", "abc123", "g" * 40, "a" * 41):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    install.validate_commit_ref(value)

    def test_installs_both_modules_disabled_by_default(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory)
            (target / ".git").mkdir()
            paths = install.install(target)
            self.assertEqual(2, len(paths))
            registry = json.loads(
                (target / ".sam/modules.v1.json").read_text(encoding="utf-8")
            )
            self.assertEqual(
                {"memento", "ynifed"},
                {item["id"] for item in registry["modules"]}
            )
            self.assertTrue(all(item["registered"] for item in registry["modules"]))
            self.assertTrue(all(item["enabled"] is False for item in registry["modules"]))
            self.assertTrue(
                (target / ".github/workflows/sam-ecosystem.yml").is_file()
            )

    def test_existing_files_are_preserved_without_force(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory)
            (target / ".git").mkdir()
            workflow_path = target / ".github/workflows/sam-ecosystem.yml"
            workflow_path.parent.mkdir(parents=True)
            workflow_path.write_text("custom: workflow\n", encoding="utf-8")
            with self.assertRaises(FileExistsError):
                install.install(target)
            self.assertEqual(
                "custom: workflow\n",
                workflow_path.read_text(encoding="utf-8")
            )
            self.assertFalse((target / ".sam/modules.v1.json").exists())

    def test_force_replaces_files_and_can_select_one_module(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory)
            (target / ".git").mkdir()
            (target / ".sam").mkdir()
            (target / ".sam/modules.v1.json").write_text("{}\n", encoding="utf-8")
            paths = install.install(target, {"memento"}, overwrite=True)
            self.assertEqual(2, len(paths))
            registry = json.loads(
                (target / ".sam/modules.v1.json").read_text(encoding="utf-8")
            )
            self.assertEqual(["memento"], [item["id"] for item in registry["modules"]])

    def test_requires_git_worktree(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaises(ValueError):
                install.install(Path(directory))


if __name__ == "__main__":
    unittest.main()
