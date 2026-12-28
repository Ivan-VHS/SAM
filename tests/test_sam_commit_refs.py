from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from tools.samctl import is_full_commit_sha, load_json, load_yaml


class ConfigEncodingTests(unittest.TestCase):
    def test_invalid_utf8_json_is_reported_as_value_error(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "config.json"
            path.write_bytes(b"\\xff\\xfe")
            with self.assertRaisesRegex(ValueError, "valid UTF-8 JSON"):
                load_json(path)

    def test_invalid_utf8_yaml_is_reported_as_value_error(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "workflow.yml"
            path.write_bytes(b"\\xff\\xfe")
            with self.assertRaisesRegex(ValueError, "UTF-8 workflow YAML"):
                load_yaml(path)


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
