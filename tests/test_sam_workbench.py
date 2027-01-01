from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

from sam_workbench.common import WorkbenchError  # noqa: E402
from sam_workbench.dependency_lab import analyze_dependencies  # noqa: E402
from sam_workbench.github_file_manager import list_files, search_files, show_file  # noqa: E402
from sam_workbench.pr_intelligence import classify_pr_risk  # noqa: E402
from sam_workbench.release_train import build_release_plan  # noqa: E402
from sam_workbench.repository_archaeology import analyze_repository  # noqa: E402
from sam_workbench.security_radar import scan_repository  # noqa: E402


def git(repo: Path, *args: str) -> str:
    result = subprocess.run(
        ["git", "-C", str(repo), *args],
        check=True,
        capture_output=True,
        text=True,
    )
    return result.stdout.strip()


def init_repo(repo: Path) -> None:
    repo.mkdir(parents=True, exist_ok=True)
    git(repo, "init", "-b", "main")
    git(repo, "config", "user.name", "SAM Workbench Tests")
    git(repo, "config", "user.email", "sam-workbench@example.invalid")


def commit_all(repo: Path) -> None:
    git(repo, "add", "-A")
    git(repo, "commit", "-m", "test: add workbench fixture")


class WorkbenchTests(unittest.TestCase):
    def test_dependency_lab_reports_missing_lock_and_unbounded_declaration(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            repo = Path(temporary)
            init_repo(repo)
            (repo / "package.json").write_text(
                json.dumps({"dependencies": {"left-pad": "^1.3.0"}}),
                encoding="utf-8",
            )
            (repo / "pyproject.toml").write_text(
                "[project]\nname = \"fixture\"\nversion = \"0.1.0\"\ndependencies = [\"requests\"]\n",
                encoding="utf-8",
            )
            commit_all(repo)

            report = analyze_dependencies(repo)
            self.assertEqual(report["manifest_count"], 2)
            codes = {item["code"] for item in report["warnings"]}
            self.assertIn("lockfile-missing", codes)
            self.assertIn("unbounded-version", codes)

    def test_archaeology_finds_internal_python_import_cycle(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            repo = Path(temporary)
            init_repo(repo)
            (repo / "alpha.py").write_text("import beta\n", encoding="utf-8")
            (repo / "beta.py").write_text("import alpha\n", encoding="utf-8")
            commit_all(repo)

            report = analyze_repository(repo)
            self.assertEqual(report["python_module_count"], 2)
            self.assertEqual(report["python_import_cycles"], [["alpha", "beta", "alpha"]])

    def test_security_radar_redacts_values_and_detects_unsafe_patterns(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            repo = Path(temporary)
            init_repo(repo)
            (repo / "config.py").write_text(
                'password = "supersecretvalue123"\n'
                'TOKEN = "ghp_123456789012345678901234567890123456"\n'
                'subprocess.run(command, shell=True)\n',
                encoding="utf-8",
            )
            commit_all(repo)

            report = scan_repository(repo)
            codes = {item["code"] for item in report["findings"]}
            serialized = json.dumps(report)
            self.assertIn("generic-secret-assignment", codes)
            self.assertIn("github-classic-token", codes)
            self.assertIn("shell-true", codes)
            self.assertNotIn("supersecretvalue123", serialized)
            self.assertNotIn("ghp_123456789012345678901234567890123456", serialized)
            self.assertFalse(report["secret_values_disclosed"])

    def test_file_manager_hides_sensitive_paths_and_redacts_preview(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            repo = Path(temporary)
            init_repo(repo)
            (repo / "README.md").write_text(
                'api_key = "sample-secret-value-123456"\n',
                encoding="utf-8",
            )
            (repo / ".env").write_text("TOKEN=sample-private-token-value\n", encoding="utf-8")
            commit_all(repo)

            listing = list_files(repo)
            self.assertNotIn(".env", [item["path"] for item in listing["files"]])
            search = search_files(repo, "api_key")
            self.assertEqual(search["count"], 1)
            self.assertNotIn("sample-secret-value-123456", search["matches"][0]["text"])
            preview = show_file(repo, "README.md")
            self.assertNotIn("sample-secret-value-123456", preview["content"])
            with self.assertRaises(WorkbenchError):
                show_file(repo, ".env")
            with self.assertRaises(WorkbenchError):
                show_file(repo, "../outside.txt")

    def test_release_train_orders_dependencies_before_consumers(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            workspace = Path(temporary)
            init_repo(workspace)
            core = workspace / "core"
            app = workspace / "app"
            init_repo(core)
            init_repo(app)
            (core / "README.md").write_text("core\n", encoding="utf-8")
            (app / "README.md").write_text("app\n", encoding="utf-8")
            commit_all(core)
            commit_all(app)
            manifest = {
                "schema": "sam.release-train.v1",
                "repositories": [
                    {"name": "app", "path": "app", "depends_on": ["core"]},
                    {"name": "core", "path": "core", "depends_on": []},
                ],
            }
            (workspace / "train.json").write_text(json.dumps(manifest), encoding="utf-8")
            commit_all(workspace)

            report = build_release_plan("train.json", workspace)
            self.assertEqual(report["release_order"], ["core", "app"])
            self.assertFalse(report["blocked"])
            self.assertEqual(report["execution"].split(";")[0], "plan-only")

    def test_release_train_rejects_dependency_cycle(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            workspace = Path(temporary)
            init_repo(workspace)
            for name in ("one", "two"):
                child = workspace / name
                init_repo(child)
                (child / "README.md").write_text(name, encoding="utf-8")
                commit_all(child)
            manifest = {
                "schema": "sam.release-train.v1",
                "repositories": [
                    {"name": "one", "path": "one", "depends_on": ["two"]},
                    {"name": "two", "path": "two", "depends_on": ["one"]},
                ],
            }
            (workspace / "cycle.json").write_text(json.dumps(manifest), encoding="utf-8")
            commit_all(workspace)

            with self.assertRaisesRegex(WorkbenchError, "cycle"):
                build_release_plan("cycle.json", workspace)

    def test_pr_risk_classifier_is_deterministic(self) -> None:
        low = classify_pr_risk([{"path": "docs/guide.md"}], 10, 2)
        high = classify_pr_risk(
            [{"path": "src/auth/session.py"}, {"path": ".github/workflows/release.yml"}],
            700,
            400,
        )
        medium = classify_pr_risk(
            [{"path": f"config/module-{index}.yaml"} for index in range(6)],
            200,
            100,
        )
        self.assertEqual(low["level"], "low")
        self.assertEqual(medium["level"], "medium")
        self.assertIn(high["level"], {"high", "critical"})
        self.assertGreater(high["score"], low["score"])


if __name__ == "__main__":
    unittest.main()
