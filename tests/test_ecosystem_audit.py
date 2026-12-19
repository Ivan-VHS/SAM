from __future__ import annotations

import importlib.util
import json
import subprocess
import tempfile
import unittest
from pathlib import Path

MODULE_PATH = Path(__file__).resolve().parents[1] / "tools" / "ecosystem_audit.py"
SPEC = importlib.util.spec_from_file_location("ecosystem_audit", MODULE_PATH)
assert SPEC and SPEC.loader
module = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(module)


class WorkflowInventoryTests(unittest.TestCase):
    def test_finds_duplicate_workflows_and_unpinned_actions(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            repo = Path(temporary)
            workflows = repo / ".github" / "workflows"
            workflows.mkdir(parents=True)
            shared = """name: Shared
on: [push]
permissions:
  contents: read
concurrency:
  group: test
jobs:
  check:
    runs-on: ubuntu-latest
    timeout-minutes: 5
    steps:
      - uses: actions/checkout@v7
"""
            (workflows / "a.yml").write_text(shared, encoding="utf-8")
            (workflows / "b.yml").write_text(shared, encoding="utf-8")
            result = module.workflow_inventory(repo)
            self.assertEqual(result["workflow_count"], 2)
            self.assertEqual(result["duplicate_workflow_groups"][0]["copies"], 2)
            self.assertEqual(result["unpinned_action_ref_count"], 2)
            self.assertEqual(result["workflows_without_explicit_permissions"], [])
            self.assertEqual(result["workflows_without_any_timeout_minutes"], [])

    def test_missing_workflow_directory_is_a_zero_count(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            result = module.workflow_inventory(Path(temporary))
            self.assertEqual(result["workflow_count"], 0)
            self.assertEqual(result["duplicate_workflow_groups"], [])


@unittest.skipUnless(
    subprocess.run(["git", "--version"], capture_output=True).returncode == 0,
    "git is required",
)
class GitMetricsTests(unittest.TestCase):
    def _git(self, repo: Path, *args: str) -> str:
        result = subprocess.run(
            ["git", "-C", str(repo), *args],
            check=True,
            capture_output=True,
            text=True,
        )
        return result.stdout.strip()

    def test_reports_git_size_large_blobs_and_lfs_pointer(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            repo = Path(temporary)
            self._git(repo, "init", "-b", "main")
            self._git(repo, "config", "user.name", "Audit Test")
            self._git(repo, "config", "user.email", "audit@example.invalid")
            (repo / "large.bin").write_bytes(b"x" * (2 * 1024 * 1024))
            pointer = repo / "asset.psd"
            pointer.write_bytes(
                b"version https://git-lfs.github.com/spec/v1\n"
                b"oid sha256:" + b"a" * 64 + b"\nsize 2048\n"
            )
            self._git(repo, "add", "large.bin", "asset.psd")
            self._git(repo, "commit", "-m", "test: add fixture files")
            result = module.git_metrics(repo, stale_days=90, large_object_mib=1)
            self.assertTrue(result["git_available"])
            self.assertGreater(result["git_common_dir_bytes"], 0)
            self.assertEqual(result["lfs_pointer_count"], 1)
            self.assertTrue(any(item["path"] == "large.bin" for item in result["large_git_blobs"]))
            self.assertEqual(result["default_branch"], "main")


class FleetTests(unittest.TestCase):
    def test_missing_clones_are_reported_not_misrepresented_as_empty(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            config = root / "fleet.json"
            config.write_text(
                json.dumps(
                    {
                        "repositories": [
                            {"repo": "Ivan-VHS/one", "enabled": True},
                            {"repo": "Ivan-VHS/two", "enabled": True},
                        ]
                    }
                ),
                encoding="utf-8",
            )
            (root / "one").mkdir()
            report = module.inspect_fleet(config, root, 90, 10)
            self.assertEqual(report["summary"]["configured_repositories"], 2)
            self.assertEqual(report["repositories"][1]["clone_status"], "not-cloned")
            self.assertEqual(report["repositories"][0]["clone_status"], "not-a-git-repository")


if __name__ == "__main__":
    unittest.main()
