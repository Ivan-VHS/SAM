from __future__ import annotations
import hashlib
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "media_generation"))
from quality_gate import validate_manifest, validate_profile
from prompt_builder import build_prompt


class MediaGenerationTests(unittest.TestCase):
    def setUp(self):
        self.profile = {
            "schema_version": 1, "project": "Test",
            "modalities": {name: {} for name in ("image", "gif", "video", "audio")},
            "modality_directions": {"gif": "stable loop"},
        }

    def test_profile_requires_all_four_media_types(self):
        self.assertEqual(validate_profile(self.profile), [])
        del self.profile["modalities"]["audio"]
        self.assertTrue(validate_profile(self.profile))

    def test_prompt_contains_modality_and_project_direction(self):
        prompt = build_prompt(self.profile, "gif", "A character waves", {"motion": "slow wave"})
        self.assertIn("MEDIA TYPE: GIF", prompt)
        self.assertIn("stable loop", prompt)
        self.assertIn("slow wave", prompt)

    def test_manifest_checks_hash_and_approval(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            file = root / "asset.png"
            file.write_bytes(b"\x89PNG\r\n\x1a\n" + b"\0" * 8 +
                             (1024).to_bytes(4, "big") + (1024).to_bytes(4, "big"))
            digest = hashlib.sha256(file.read_bytes()).hexdigest()
            manifest = {"schema_version": 1, "assets": [{
                "asset_id": "a", "modality": "image", "file": "asset.png",
                "provider": "ChatGPT", "model": "test", "prompt": "test",
                "created_at": "2027-01-01T00:00:00Z", "rights_note": "checked",
                "review_status": "approved", "sha256": digest,
            }]}
            result = validate_manifest(manifest, root, self.profile, True)
            self.assertEqual(result["errors"], [])
            manifest["assets"][0]["sha256"] = "0" * 64
            self.assertTrue(validate_manifest(manifest, root, self.profile)["errors"])

    def test_manifest_rejects_parent_paths(self):
        manifest = {"schema_version": 1, "assets": [{
            "asset_id": "a", "modality": "image", "file": "../outside.png",
            "provider": "p", "model": "m", "prompt": "x", "created_at": "now",
            "rights_note": "checked", "review_status": "approved", "sha256": "0" * 64,
        }]}
        with tempfile.TemporaryDirectory() as folder:
            self.assertTrue(validate_manifest(manifest, Path(folder), self.profile)["errors"])


if __name__ == "__main__":
    unittest.main()
