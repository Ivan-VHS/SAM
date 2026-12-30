"""Unit tests for SAM's native control-center service layer."""
from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from sam import control_center as server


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




class BranchAndDocumentationValidationTests(unittest.TestCase):
    def test_safe_branch_name_accepts_nested_feature_ref(self):
        self.assertEqual(server.safe_branch_name("feature/control-center-v2"), "feature/control-center-v2")

    def test_safe_branch_name_rejects_traversal_and_git_reserved_segments(self):
        for value in ("../main", "feature/../main", "refs//heads", "feature/.lock", "feature/name..part", "/main"):
            with self.subTest(value=value):
                with self.assertRaises(server.ApiError):
                    server.safe_branch_name(value)

    def test_safe_doc_path_accepts_docs_and_readme(self):
        self.assertEqual(server.safe_doc_path("docs/OPERATIONS.md"), "docs/OPERATIONS.md")
        self.assertEqual(server.safe_doc_path("README.uk.md"), "README.uk.md")

    def test_safe_doc_path_rejects_outside_paths_and_traversal(self):
        for value in ("src/main.py", "../README.md", "docs/../SECURITY.md", "docs/file.txt"):
            with self.subTest(value=value):
                with self.assertRaises(server.ApiError):
                    server.safe_doc_path(value)


class ReviewAndAccessSafetyTests(FleetAllowListTests):
    def test_admin_role_cannot_be_granted_from_sam(self):
        replies = [
            {"archived": False, "owner": {"login": "Ivan-VHS"}},
            {"login": "operator"},
        ]
        with patch.object(server, "api", side_effect=replies), patch.object(server, "api_write") as write:
            with self.assertRaises(server.ApiError) as context:
                server.change_collaborator("Ivan-VHS/SAM", "external-user", "admin")
        self.assertEqual(context.exception.status, 400)
        write.assert_not_called()

    def test_repository_owner_cannot_be_removed(self):
        with patch.object(server, "api", return_value={"archived": False, "owner": {"login": "Ivan-VHS"}}), patch.object(server, "api_write") as write:
            with self.assertRaises(server.ApiError) as context:
                server.change_collaborator("Ivan-VHS/SAM", "Ivan-VHS", None)
        self.assertEqual(context.exception.status, 403)
        write.assert_not_called()

    def test_operator_cannot_remove_themselves(self):
        replies = [
            {"archived": False, "owner": {"login": "org-owner"}},
            {"login": "operator"},
        ]
        with patch.object(server, "api", side_effect=replies), patch.object(server, "api_write") as write:
            with self.assertRaises(server.ApiError) as context:
                server.change_collaborator("Ivan-VHS/SAM", "operator", None)
        self.assertEqual(context.exception.status, 403)
        write.assert_not_called()

    def test_pr_author_cannot_approve_own_review(self):
        replies = [
            {"state": "open", "merged": False, "user": {"login": "operator"},
             "head": {"sha": "a" * 40}},
            {"login": "operator"},
        ]
        with patch.object(server, "api", side_effect=replies), patch.object(server, "api_write") as write:
            with self.assertRaises(server.ApiError) as context:
                server.submit_review("Ivan-VHS/SAM", 1, "APPROVE", "Looks good.")
        self.assertEqual(context.exception.status, 403)
        write.assert_not_called()

    def test_closed_pr_cannot_receive_review(self):
        replies = [{"state": "closed", "merged": False, "user": {"login": "author"}}]
        with patch.object(server, "api", side_effect=replies), patch.object(server, "api_write") as write:
            with self.assertRaises(server.ApiError) as context:
                server.submit_review("Ivan-VHS/SAM", 1, "COMMENT", "Please check this.")
        self.assertEqual(context.exception.status, 409)
        write.assert_not_called()


class WorkflowSafetyTests(FleetAllowListTests):
    def test_dispatch_requires_active_workflow(self):
        with patch.object(server, "api", return_value={"state": "disabled"}), patch.object(server, "api_write") as write:
            with self.assertRaises(server.ApiError) as context:
                server.dispatch_workflow("Ivan-VHS/SAM", "123", "main", {})
        self.assertEqual(context.exception.status, 409)
        write.assert_not_called()

    def test_cancel_requires_active_or_queued_run(self):
        with patch.object(server, "api", return_value={"status": "completed"}), patch.object(server, "api_write") as write:
            with self.assertRaises(server.ApiError) as context:
                server.cancel_workflow_run("Ivan-VHS/SAM", "123")
        self.assertEqual(context.exception.status, 409)
        write.assert_not_called()


class LocalAuditLedgerTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.original = server.STATE_DIR
        self.original_db = server.AUDIT_DB
        server.STATE_DIR = Path(self.temp.name)
        server.AUDIT_DB = Path(self.temp.name) / "events.sqlite3"

    def tearDown(self):
        server.STATE_DIR = self.original
        server.AUDIT_DB = self.original_db
        self.temp.cleanup()

    def test_event_receipt_is_persisted_without_secrets(self):
        with patch.object(server, "api", return_value={"login": "operator"}):
            server.record_event("Ivan-VHS/SAM", "branch.create", "feature/x", {"base": "main"})
        rows = server.audit_events("Ivan-VHS/SAM")
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["actor"], "operator")
        self.assertEqual(rows[0]["action"], "branch.create")
        self.assertEqual(rows[0]["details"]["base"], "main")




class ReviewThreadSafetyTests(FleetAllowListTests):
    def test_invalid_thread_id_is_rejected_before_github_mutation(self):
        with patch.object(server, "review_threads") as fetch, patch.object(server, "graphql") as mutate:
            with self.assertRaises(server.ApiError) as context:
                server.set_review_thread("Ivan-VHS/SAM", 1, "../thread", True)
        self.assertEqual(context.exception.status, 400)
        fetch.assert_not_called()
        mutate.assert_not_called()

    def test_thread_must_belong_to_selected_pull_request(self):
        with patch.object(server, "review_threads", return_value={"threads": [], "truncated": False}), patch.object(server, "graphql") as mutate:
            with self.assertRaises(server.ApiError) as context:
                server.set_review_thread("Ivan-VHS/SAM", 1, "PRRT_abcdefghijk", True)
        self.assertEqual(context.exception.status, 404)
        mutate.assert_not_called()

    def test_unchanged_thread_state_is_idempotent(self):
        with patch.object(server, "review_threads", return_value={
            "threads": [{"id": "PRRT_abcdefghijk", "isResolved": True}],
            "truncated": False,
        }), patch.object(server, "graphql") as mutate:
            result = server.set_review_thread("Ivan-VHS/SAM", 1, "PRRT_abcdefghijk", True)
        self.assertTrue(result["unchanged"])
        mutate.assert_not_called()




class IssueAndPullRequestLifecycleTests(FleetAllowListTests):
    def test_issue_creation_rejects_blank_title_before_remote_write(self):
        with patch.object(server, "allowed_repo", return_value="Ivan-VHS/SAM"), patch.object(server, "api") as read, patch.object(server, "api_write") as write:
            with self.assertRaises(server.ApiError) as context:
                server.create_issue("Ivan-VHS/SAM", "  ", "", [], [])
        self.assertEqual(context.exception.status, 400)
        read.assert_not_called()
        write.assert_not_called()

    def test_issue_update_rejects_pull_request_number(self):
        with patch.object(server, "api", return_value={"pull_request": {"url": "https://api.github.com/..."} }), patch.object(server, "api_write") as write:
            with self.assertRaises(server.ApiError) as context:
                server.update_issue_fields("Ivan-VHS/SAM", 12, "New title", None, None, None, None)
        self.assertEqual(context.exception.status, 409)
        write.assert_not_called()

    def test_issue_update_rejects_empty_patch(self):
        with patch.object(server, "api", return_value={"state": "open"}), patch.object(server, "api_write") as write:
            with self.assertRaises(server.ApiError) as context:
                server.update_issue_fields("Ivan-VHS/SAM", 12, None, None, None, None, None)
        self.assertEqual(context.exception.status, 400)
        write.assert_not_called()

    def test_comment_requires_open_issue(self):
        with patch.object(server, "api", return_value={"state": "closed"}), patch.object(server, "api_write") as write:
            with self.assertRaises(server.ApiError) as context:
                server.comment_issue("Ivan-VHS/SAM", 12, "This is a comment.")
        self.assertEqual(context.exception.status, 409)
        write.assert_not_called()

    def test_merged_pull_request_metadata_cannot_be_changed(self):
        with patch.object(server, "api", return_value={"merged": True}), patch.object(server, "api_write") as write:
            with self.assertRaises(server.ApiError) as context:
                server.update_pull_metadata("Ivan-VHS/SAM", 18, "New title", None, None, None)
        self.assertEqual(context.exception.status, 409)
        write.assert_not_called()

    def test_pull_request_update_requires_at_least_one_field(self):
        with patch.object(server, "api", return_value={"merged": False}), patch.object(server, "api_write") as write:
            with self.assertRaises(server.ApiError) as context:
                server.update_pull_metadata("Ivan-VHS/SAM", 18, None, None, None, None)
        self.assertEqual(context.exception.status, 400)
        write.assert_not_called()




class ReleaseLifecycleSafetyTests(FleetAllowListTests):
    def test_tag_validation_rejects_traversal(self):
        for tag in ("../release", "release/../v1", "v1..2", "/v1.0.0"):
            with self.subTest(tag=tag):
                with self.assertRaises(server.ApiError):
                    server.safe_tag_name(tag)

    def test_release_creation_rejects_invalid_tag_before_api_write(self):
        with patch.object(server, "api_write") as write:
            with self.assertRaises(server.ApiError) as context:
                server.create_draft_release("Ivan-VHS/SAM", "../tag", "", "", False)
        self.assertEqual(context.exception.status, 400)
        write.assert_not_called()

    def test_only_draft_release_can_be_published(self):
        with patch.object(server, "api", return_value={"draft": False}), patch.object(server, "api_write") as write:
            with self.assertRaises(server.ApiError) as context:
                server.publish_release("Ivan-VHS/SAM", "42")
        self.assertEqual(context.exception.status, 409)
        write.assert_not_called()

    def test_invalid_release_id_never_reaches_github(self):
        with patch.object(server, "api") as fetch:
            with self.assertRaises(server.ApiError):
                server.publish_release("Ivan-VHS/SAM", "42/../../issues")
        fetch.assert_not_called()




class WorkflowSourceControlTests(FleetAllowListTests):
    def test_workflow_path_accepts_workflow_yaml(self):
        self.assertEqual(
            server.safe_workflow_path(".github/workflows/release.yml"),
            ".github/workflows/release.yml"
        )
        self.assertEqual(
            server.safe_workflow_path(".github/workflows/ci/native-build.yaml"),
            ".github/workflows/ci/native-build.yaml"
        )

    def test_workflow_path_rejects_external_paths_and_traversal(self):
        for path in ("README.md", "../workflow.yml", ".github/workflows/../../secret.yml",
                     ".github/actions/action.yml", ".github/workflows/ci.txt"):
            with self.subTest(path=path):
                with self.assertRaises(server.ApiError):
                    server.safe_workflow_path(path)

    def test_archived_repository_cannot_change_workflow_source(self):
        responses = [
            {"archived": True, "default_branch": "main"},
        ]
        with patch.object(server, "api", side_effect=responses), patch.object(server, "api_write") as write:
            with self.assertRaises(server.ApiError) as context:
                server.change_workflow_file(
                    "Ivan-VHS/SAM", ".github/workflows/ci.yml",
                    "ci: update tests", "", "name: CI\\non: push\\n"
                )
        self.assertEqual(context.exception.status, 409)
        write.assert_not_called()




class BranchLifecycleSafetyTests(FleetAllowListTests):
    def test_branch_with_open_pull_request_cannot_be_deleted(self):
        replies = [
            {"default_branch": "main", "owner": {"login": "Ivan-VHS"}},
            {"protected": False},
            [{"number": 55, "head": {"ref": "feature/in-use"}}],
        ]
        with patch.object(server, "api", side_effect=replies), patch.object(server, "api_write") as write:
            with self.assertRaises(server.ApiError) as context:
                server.delete_branch("Ivan-VHS/SAM", "feature/in-use")
        self.assertEqual(context.exception.status, 409)
        self.assertIn("open pull request", str(context.exception))
        write.assert_not_called()




class CacheInvalidationTests(unittest.TestCase):
    def test_successful_github_mutation_invalidates_cached_snapshots(self):
        with server.CACHE_LOCK:
            server.CACHE.clear()
            server.CACHE["example"] = (0.0, {"stale": True})
        result = __import__("subprocess").CompletedProcess(
            args=["gh", "api"], returncode=0, stdout='{"id":1}', stderr=""
        )
        with patch.object(server.subprocess, "run", return_value=result):
            value = server.api_write("POST", "/repos/Ivan-VHS/SAM/issues", {"title": "Example"})
        self.assertEqual(value, {"id": 1})
        with server.CACHE_LOCK:
            self.assertEqual(server.CACHE, {})



if __name__ == "__main__":
    unittest.main()
