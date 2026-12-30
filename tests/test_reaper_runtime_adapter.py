from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from sam.reaper import PIN, REPOSITORY, RUNTIME_DIR, _safe_runtime_directory, uninstall


class ReaperRuntimeAdapterTests(unittest.TestCase):
    def test_runtime_is_pinned_and_isolated(self) -> None:
        self.assertEqual(REPOSITORY, "Ivan-VHS/Reaper")
        self.assertEqual(len(PIN), 40)
        self.assertTrue(all(character in "0123456789abcdef" for character in PIN))
        with tempfile.TemporaryDirectory() as temp:
            target = _safe_runtime_directory(Path(temp))
            self.assertEqual(target.relative_to(Path(temp)), RUNTIME_DIR)

    def test_uninstall_requires_exact_confirmation(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            self.assertEqual(uninstall(root, None), 2)
            self.assertFalse((root / RUNTIME_DIR).exists())
            self.assertEqual(uninstall(root, "REMOVE-REAPER"), 0)

    def test_runtime_parent_symlink_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as temp, tempfile.TemporaryDirectory() as outside:
            root = Path(temp)
            (root / ".sam-runtime").symlink_to(Path(outside), target_is_directory=True)
            with self.assertRaises(ValueError):
                _safe_runtime_directory(root)


if __name__ == "__main__":
    unittest.main()
