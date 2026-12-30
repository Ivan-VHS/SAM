from __future__ import annotations

import os
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from sam.bridge import mcp_server


class ProtocolTests(unittest.TestCase):
    def test_initialize_and_catalog(self) -> None:
        reply = mcp_server.handle_message({
            "jsonrpc": "2.0", "id": 1, "method": "initialize",
            "params": {"protocolVersion": "2025-11-25"},
        })
        self.assertEqual(reply["result"]["serverInfo"]["name"], "sam-local-workbench")
        names = {item["name"] for item in mcp_server.handle_message({
            "jsonrpc": "2.0", "id": 2, "method": "tools/list"})["result"]["tools"]}
        self.assertTrue({"sam_git_status", "sam_git_push", "sam_read_file", "sam_write_file", "sam_git_log"} <= names)

    def test_notification_has_no_response(self) -> None:
        self.assertIsNone(mcp_server.handle_message({"jsonrpc": "2.0", "method": "notifications/initialized"}))


class BoundaryTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.repo = self.root / "repo"
        self.repo.mkdir()
        subprocess.run(["git", "init", str(self.repo)], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    def test_repo_must_be_inside_workspace(self) -> None:
        with patch.dict(os.environ, {"SAM_WORKSPACE_ROOTS": str(self.root)}):
            self.assertEqual(mcp_server.resolve_repo(str(self.repo)), self.repo.resolve())
            with self.assertRaisesRegex(ValueError, "inside SAM_WORKSPACE_ROOTS"):
                mcp_server.resolve_repo(str(Path.home()))

    def test_secret_and_traversal_paths_are_blocked(self) -> None:
        with self.assertRaisesRegex(ValueError, "credential"):
            mcp_server.safe_relative(self.repo, ".env", write=True)
        with self.assertRaisesRegex(ValueError, "credential"):
            mcp_server.safe_relative(self.repo, ".env.development", write=True)
        with self.assertRaisesRegex(ValueError, "canonical"):
            mcp_server.safe_relative(self.repo, "C:\\outside.txt", write=True)
        with self.assertRaisesRegex(ValueError, "canonical"):
            mcp_server.safe_relative(self.repo, "../outside.txt", write=True)
        with self.assertRaisesRegex(ValueError, ".git"):
            mcp_server.safe_relative(self.repo, ".git/config", write=True)

    def test_write_operations_require_confirmation(self) -> None:
        with self.assertRaisesRegex(ValueError, "confirmed=true"):
            mcp_server.require_confirmation({"confirmed": False})
        mcp_server.require_confirmation({"confirmed": True})

    def test_branch_and_stage_require_confirmation(self) -> None:
        with patch.dict(os.environ, {"SAM_WORKSPACE_ROOTS": str(self.root)}):
            with self.assertRaisesRegex(ValueError, "confirmed=true"):
                mcp_server.git_branch_create({"repo_path": str(self.repo), "branch": "test"})
            with self.assertRaisesRegex(ValueError, "confirmed=true"):
                mcp_server.git_stage({"repo_path": str(self.repo), "paths": ["README.md"]})


if __name__ == "__main__":
    unittest.main()
