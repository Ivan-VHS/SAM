from __future__ import annotations

import unittest

from tools.samctl import is_full_commit_sha


class FullCommitShaTests(unittest.TestCase):
    def test_accepts_sha1_and_sha256(self) -> None:
        self.assertTrue(is_full_commit_sha("a" * 40))
        self.assertTrue(is_full_commit_sha("b" * 64))

    def test_rejects_branch_tags_and_malformed_values(self) -> None:
        for value in ("main", "v1.0.0", "a" * 39, "a" * 41, "g" * 40):
            with self.subTest(value=value):
                self.assertFalse(is_full_commit_sha(value))


if __name__ == "__main__":
    unittest.main()
