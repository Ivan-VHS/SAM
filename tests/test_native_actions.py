from __future__ import annotations

import unittest
from unittest.mock import patch

from sam import native_actions


class NativeActionBridgeTests(unittest.TestCase):
    def test_preview_validates_arguments_without_calling_the_action(self) -> None:
        with patch.dict(native_actions.ACTION_HANDLERS, {"create_branch": lambda **kwargs: self.fail("must not execute")}):
            result = native_actions.preview_action(
                "create_branch", {"repo": "Ivan-VHS/SAM", "name": "feature/test", "base": "main"}
            )
        self.assertEqual(result["schema"], "sam.native-action-preview.v1")
        self.assertEqual(result["action"], "create_branch")

    def test_unknown_action_fails_closed(self) -> None:
        with self.assertRaisesRegex(ValueError, "Unsupported SAM action"):
            native_actions.preview_action("delete_repository", {})

    def test_missing_and_unknown_arguments_are_rejected(self) -> None:
        with self.assertRaisesRegex(ValueError, "Missing required arguments"):
            native_actions.preview_action("create_branch", {"repo": "Ivan-VHS/SAM"})
        with self.assertRaisesRegex(ValueError, "Unknown arguments"):
            native_actions.preview_action(
                "create_branch", {"repo": "Ivan-VHS/SAM", "name": "feature/test", "base": "main", "force": True}
            )

    def test_mutation_requires_typed_apply_confirmation(self) -> None:
        called = []
        with patch.dict(native_actions.ACTION_HANDLERS, {"create_branch": lambda **kwargs: called.append(kwargs)}):
            with self.assertRaisesRegex(ValueError, "APPLY"):
                native_actions.execute_action("create_branch", {
                    "repo": "Ivan-VHS/SAM", "name": "feature/test", "base": "main"
                }, "yes")
            self.assertEqual(called, [])

    def test_confirmed_action_delegates_once_to_existing_service(self) -> None:
        expected = {"created": True, "branch": "feature/test"}
        with patch.dict(native_actions.ACTION_HANDLERS, {"create_branch": lambda **kwargs: expected}) as handlers:
            result = native_actions.execute_action("create_branch", {
                "repo": "Ivan-VHS/SAM", "name": "feature/test", "base": "main"
            }, "APPLY")
        self.assertEqual(result["status"], "completed")
        self.assertEqual(result["result"], expected)


if __name__ == "__main__":
    unittest.main()
