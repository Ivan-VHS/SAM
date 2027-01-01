from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import chatgpt_media  # noqa: E402


class ChatGPTMediaPipelineTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.profile = chatgpt_media.load_profile(ROOT / "config" / "chatgpt-media-pipeline.v1.json")

    def test_profile_is_project_specific_and_valid(self):
        self.assertTrue(self.profile["project"])
        self.assertEqual(chatgpt_media.validate_profile(self.profile), [])

    def test_gif_prompt_requires_seamless_motion(self):
        prompt = chatgpt_media.build_prompt(self.profile, "gif", "Animate the project mark.")
        self.assertIn("seamless", prompt.lower())
        self.assertIn("continuity locks", prompt.lower())

    def test_video_prompt_separates_plan_from_render(self):
        prompt = chatgpt_media.build_prompt(self.profile, "video", "Explain the project.")
        self.assertIn("shot list", prompt.lower())
        self.assertIn("only when", prompt.lower())

    def test_manifest_accepts_well_formed_gif(self):
        manifest = {
            "schema_version": 1,
            "project": self.profile["project"],
            "media_type": "gif",
            "title": "Test loop",
            "prompt": "A clear looping action.",
            "outputs": [{
                "path": "out/test.gif", "format": "gif", "width": 640, "height": 640,
                "duration_seconds": 4, "fps": 12, "loop": True
            }]
        }
        self.assertEqual(chatgpt_media.validate_manifest(self.profile, manifest), [])

    def test_manifest_rejects_path_traversal(self):
        manifest = {
            "schema_version": 1,
            "project": self.profile["project"],
            "media_type": "gif",
            "title": "Test loop",
            "prompt": "A clear looping action.",
            "outputs": [{
                "path": "../../private.gif", "format": "gif", "width": 640, "height": 640,
                "duration_seconds": 4, "fps": 12, "loop": True
            }]
        }
        errors = chatgpt_media.validate_manifest(self.profile, manifest)
        self.assertTrue(any("safe relative path" in error for error in errors))

    def test_manifest_rejects_foreign_project(self):
        manifest = {
            "schema_version": 1,
            "project": "not-this-project",
            "media_type": "gif",
            "title": "Test loop",
            "prompt": "A clear looping action.",
            "outputs": [{
                "path": "out/test.gif", "format": "gif", "width": 640, "height": 640,
                "duration_seconds": 4, "fps": 12, "loop": True
            }]
        }
        errors = chatgpt_media.validate_manifest(self.profile, manifest)
        self.assertTrue(any("project must equal" in error for error in errors))

    def test_manifest_rejects_non_looping_gif(self):
        manifest = {
            "schema_version": 1,
            "project": self.profile["project"],
            "media_type": "gif",
            "title": "Test loop",
            "prompt": "A clear looping action.",
            "outputs": [{
                "path": "out/test.gif", "format": "gif", "width": 640, "height": 640,
                "duration_seconds": 4, "fps": 12, "loop": False
            }]
        }
        errors = chatgpt_media.validate_manifest(self.profile, manifest)
        self.assertTrue(any("loop must be true" in error for error in errors))

    def test_prompt_rejects_unsupported_ratio(self):
        with self.assertRaises(ValueError):
            chatgpt_media.build_prompt(self.profile, "gif", "Animate this.", "3:2")


if __name__ == "__main__":
    unittest.main()
