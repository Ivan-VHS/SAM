from __future__ import annotations

import subprocess
import tempfile
import unittest
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

from sam_workbench.common import WorkbenchError
from sam_workbench.git_blob_manager import (
    compare_blobs, create_blob, export_blob, inspect_blob, list_blobs, verify_blob,
)


def git(repo: Path, *args: str) -> str:
    result = subprocess.run(["git", "-C", str(repo), *args], check=True,
                           capture_output=True, text=True, shell=False)
    return result.stdout.strip()


def init_repo(repo: Path, *, sha256: bool = False) -> None:
    repo.mkdir(parents=True, exist_ok=True)
    args = ["git", "init", "-b", "main"]
    if sha256:
        args.insert(2, "--object-format=sha256")
    result = subprocess.run(args + [str(repo)], check=False, capture_output=True, text=True)
    if result.returncode:
        raise unittest.SkipTest("installed Git does not support SHA-256 repositories")
    git(repo, "config", "user.name", "SAM Blob Tests")
    git(repo, "config", "user.email", "sam-blob@example.invalid")


def commit_all(repo: Path) -> None:
    git(repo, "add", "-A")
    git(repo, "commit", "-m", "test: add blob fixtures")


class GitBlobTests(unittest.TestCase):
    def test_binary_round_trip_preserves_every_byte_and_does_not_change_index(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            repo = root / "repo"
            init_repo(repo)
            original = root / "payload.bin"
            payload = bytes(range(256)) * 257 + b"\x00\xff\xfe\x80SAM\n"
            original.write_bytes(payload)

            created = create_blob(repo, original)
            self.assertTrue(created["sha"])
            self.assertEqual(created["size_bytes"], len(payload))
            self.assertFalse(created["commit_created"])
            self.assertFalse(created["remote_uploaded"])
            self.assertEqual(git(repo, "status", "--porcelain"), "")
            self.assertEqual(inspect_blob(repo, created["sha"])["type"], "blob")

            exported = root / "out" / "restored.bin"
            report = export_blob(repo, created["sha"], exported)
            self.assertTrue(report["bytes_verified"])
            self.assertEqual(exported.read_bytes(), payload)
            self.assertTrue(verify_blob(repo, created["sha"], exported)["matches"])

    def test_create_and_verify_use_git_raw_bytes_not_text_filters(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary); repo = root / "repo"; init_repo(repo)
            (repo / ".gitattributes").write_text("*.dat text eol=crlf\n", encoding="utf-8")
            source = root / "bytes.dat"; source.write_bytes(b"a\r\nb\x00\xff\n")
            created = create_blob(repo, source)
            self.assertTrue(verify_blob(repo, created["sha"], source)["matches"])
            source.write_bytes(b"changed")
            self.assertFalse(verify_blob(repo, created["sha"], source)["matches"])

    def test_list_blobs_reads_tree_metadata_and_filters_prefix(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            repo = Path(temporary); init_repo(repo)
            (repo / "src").mkdir(); (repo / "docs").mkdir()
            (repo / "src" / "data.bin").write_bytes(b"\x00\x01\xff")
            (repo / "docs" / "guide.md").write_text("guide\n", encoding="utf-8")
            (repo / ".env").write_text("TOKEN=hidden\n", encoding="utf-8")
            commit_all(repo)
            listed = list_blobs(repo, prefix="src")
            self.assertEqual(listed["count"], 1)
            self.assertEqual(listed["blobs"][0]["path"], "src/data.bin")
            self.assertEqual(listed["blobs"][0]["size_bytes"], 3)
            all_visible = list_blobs(repo)
            self.assertNotIn(".env", [row["path"] for row in all_visible["blobs"]])
            with_sensitive = list_blobs(repo, include_sensitive=True)
            self.assertIn(".env", [row["path"] for row in with_sensitive["blobs"]])

    def test_export_never_overwrites_without_explicit_force(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary); repo = root / "repo"; init_repo(repo)
            source = root / "sample.bin"; source.write_bytes(b"original")
            created = create_blob(repo, source)
            target = root / "target.bin"; target.write_bytes(b"keep me")
            with self.assertRaisesRegex(WorkbenchError, "already exists"):
                export_blob(repo, created["sha"], target)
            self.assertEqual(target.read_bytes(), b"keep me")
            export_blob(repo, created["sha"], target, overwrite=True)
            self.assertEqual(target.read_bytes(), b"original")

    def test_blob_comparison_distinguishes_identical_and_different_bytes(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary); repo = root / "repo"; init_repo(repo)
            left = root / "left.bin"; right = root / "right.bin"; same = root / "same.bin"
            left.write_bytes(b"one\x00two"); right.write_bytes(b"one\x00three"); same.write_bytes(b"one\x00two")
            a = create_blob(repo, left)["sha"]
            b = create_blob(repo, right)["sha"]
            c = create_blob(repo, same)["sha"]
            self.assertFalse(compare_blobs(repo, a, b)["same_content"])
            self.assertTrue(compare_blobs(repo, a, c)["same_content"])

    def test_rejects_non_blob_objects_and_malformed_object_ids(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            repo = Path(temporary); init_repo(repo)
            (repo / "README.md").write_text("hello\n", encoding="utf-8"); commit_all(repo)
            commit_sha = git(repo, "rev-parse", "HEAD")
            with self.assertRaisesRegex(WorkbenchError, "not a blob"):
                inspect_blob(repo, commit_sha)
            with self.assertRaisesRegex(WorkbenchError, f"full {len(commit_sha)}-character"):
                inspect_blob(repo, "abc")

    def test_sensitive_inputs_and_symlinks_are_blocked_by_default(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary); repo = root / "repo"; init_repo(repo)
            secret = root / ".env.local"; secret.write_text("TOKEN=private", encoding="utf-8")
            with self.assertRaisesRegex(WorkbenchError, "sensitive input"):
                create_blob(repo, secret)
            self.assertTrue(create_blob(repo, secret, include_sensitive=True)["sha"])
            target = root / "target.bin"; target.write_bytes(b"data")
            link = root / "link.bin"
            try:
                link.symlink_to(target)
            except OSError:
                self.skipTest("symlinks unavailable on this host")
            with self.assertRaisesRegex(WorkbenchError, "symbolic-link"):
                create_blob(repo, link)

    def test_sha256_repository_uses_full_sha256_object_ids(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary); repo = root / "repo"
            init_repo(repo, sha256=True)
            source = root / "wide.bin"; source.write_bytes(b"sha256 blob")
            created = create_blob(repo, source)
            self.assertEqual(len(created["sha"]), 64)
            self.assertTrue(verify_blob(repo, created["sha"], source)["matches"])


if __name__ == "__main__":
    unittest.main()
