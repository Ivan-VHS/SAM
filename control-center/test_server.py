"""Unit tests for SAM's local control-center service."""
from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import server


class FleetAllowListTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.config = Path(self.temp.name) / "fleet.json"
        self.config.write_text(json.dumps({
            "repositories": [
                {"repo": "Ivan-VHS/SAM", "enabled": True},
                {"repo": "Ivan-VHS/DAK", "enabled": True},
                {"repo": "Ivan-VHS/DAK", "enabled": True},
                {"repo": "Ivan-VHS/Archive", "enabled": False},
            ]
        }), encoding="utf-8")
        self.original = server.FLEET_FILE
        server.FLEET_FILE = self.config

    def tearDown(self):
        server.FLEET_FILE = self.original
        self.temp.cleanup()

    def test_fleet_returns_unique_enabled_repositories(self):
        self.assertEqual(server.fleet(), ["Ivan-VHS/SAM", "Ivan-VHS/DAK"])

    def test_disabled_or_unlisted_repository_is_rejected(self):
        with self.assertRaises(server.ApiError) as context:
            server.allowed_repo("Ivan-VHS/Archive")
        self.assertEqual(context.exception.status, 403)

    def test_invalid_repository_name_is_rejected(self):
        with self.assertRaises(server.ApiError) as context:
            server.allowed_repo("../SAM")
        self.assertEqual(context.exception.status, 400)

    def test_malformed_fleet_configuration_fails_closed(self):
        self.config.write_text("{broken", encoding="utf-8")
        with self.assertRaises(server.ApiError):
            server.fleet()


class GitHubActionTests(FleetAllowListTests):
    def test_retry_is_limited_to_completed_failed_runs(self):
        with patch.object(server, "api", return_value={
            "status": "completed", "conclusion": "failure"
        }), patch.object(server, "command", return_value="queued") as run:
            result = server.retry_run("Ivan-VHS/SAM", "12345")
        self.assertTrue(result["success"])
        run.assert_called_once_with(
            ["gh", "run", "rerun", "12345", "--failed", "-R", "Ivan-VHS/SAM"],
            timeout=90
        )

    def test_successful_run_cannot_be_retried_through_failure_action(self):
        with patch.object(server, "api", return_value={
            "status": "completed", "conclusion": "success"
        }), patch.object(server, "command") as run:
            with self.assertRaises(server.ApiError) as context:
                server.retry_run("Ivan-VHS/SAM", "12345")
        self.assertEqual(context.exception.status, 409)
        run.assert_not_called()

    def test_in_progress_run_cannot_be_retried(self):
        with patch.object(server, "api", return_value={
            "status": "in_progress", "conclusion": None
        }), patch.object(server, "command") as run:
            with self.assertRaises(server.ApiError):
                server.retry_run("Ivan-VHS/SAM", "12345")
        run.assert_not_called()

    def test_invalid_run_id_never_reaches_github(self):
        with patch.object(server, "api") as fetch:
            with self.assertRaises(server.ApiError):
                server.retry_run("Ivan-VHS/SAM", "12345/../../issues")
        fetch.assert_not_called()

    def test_unknown_queue_mode_is_rejected(self):
        with self.assertRaises(server.ApiError) as context:
            server.queue("merge-now")
        self.assertEqual(context.exception.status, 400)


class ApiBoundaryTests(unittest.TestCase):
    def test_endpoint_must_be_absolute_api_path(self):
        with patch.object(server, "command") as run:
            with self.assertRaises(server.ApiError):
                server.api("repos/Ivan-VHS/SAM")
        run.assert_not_called()

    def test_endpoint_rejects_newline_injection(self):
        with patch.object(server, "command") as run:
            with self.assertRaises(server.ApiError):
                server.api("/user\n--paginate")
        run.assert_not_called()


if __name__ == "__main__":
    unittest.main()
