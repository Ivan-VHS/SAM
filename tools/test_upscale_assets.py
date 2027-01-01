from __future__ import annotations

import hashlib
from pathlib import Path
import tempfile
import unittest

from PIL import Image

from upscale_assets import (
    UpscaleError,
    _self_test,
    load_profile,
    upscale_file,
)


class UpscaleAssetTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)

    def _image(self, name: str = "source.png") -> Path:
        path = self.root / name
        image = Image.new("RGBA", (2, 2))
        image.putdata([
            (255, 0, 0, 255), (0, 255, 0, 255),
            (0, 0, 255, 255), (255, 255, 255, 0),
        ])
        image.save(path)
        return path

    def test_repository_profile_is_valid_and_read_only(self) -> None:
        profile = load_profile()
        self.assertEqual(profile["schema"], "vhs.upscaling.profile.v1")
        self.assertEqual(profile["source_policy"], "read-only")
        self.assertIn(profile["default_method"], profile["supported_methods"])
        self.assertGreater(profile["max_scale"], 1.0)

    def test_in_memory_resampler_smoke_test(self) -> None:
        _self_test()

    def test_upscale_file_preserves_source_and_alpha(self) -> None:
        source = self._image()
        destination = self.root / "upscaled.png"
        source_digest = hashlib.sha256(source.read_bytes()).hexdigest()
        width, height = upscale_file(
            source, destination, scale=2.0, method="lanczos",
            max_dimension=16, max_output_pixels=256,
        )
        self.assertEqual((width, height), (4, 4))
        self.assertEqual(hashlib.sha256(source.read_bytes()).hexdigest(), source_digest)
        with Image.open(destination) as result:
            self.assertEqual(result.size, (4, 4))
            self.assertEqual(result.mode, "RGBA")

    def test_all_filters_produce_expected_dimensions(self) -> None:
        source = self._image()
        for method in ("nearest", "bilinear", "bicubic", "lanczos"):
            with self.subTest(method=method):
                destination = self.root / f"{method}.png"
                upscale_file(
                    source, destination, scale=2.0, method=method,
                    max_dimension=16, max_output_pixels=256,
                )
                with Image.open(destination) as result:
                    self.assertEqual(result.size, (4, 4))

    def test_existing_output_is_never_replaced_without_opt_in(self) -> None:
        source = self._image()
        destination = self.root / "result.png"
        destination.write_bytes(b"owned output")
        with self.assertRaisesRegex(UpscaleError, "already exists"):
            upscale_file(
                source, destination, scale=2.0, method="nearest",
                max_dimension=16, max_output_pixels=256,
            )
        self.assertEqual(destination.read_bytes(), b"owned output")

    def test_bad_scale_and_filter_are_rejected(self) -> None:
        source = self._image()
        with self.assertRaises(UpscaleError):
            upscale_file(source, self.root / "bad-scale.png", scale=1.0,
                         method="nearest", max_dimension=16, max_output_pixels=256)
        with self.assertRaises(UpscaleError):
            upscale_file(source, self.root / "bad-filter.png", scale=2.0,
                         method="magic", max_dimension=16, max_output_pixels=256)

    def test_output_dimension_and_pixel_budgets_are_enforced(self) -> None:
        source = self._image()
        with self.assertRaisesRegex(UpscaleError, "dimension limit"):
            upscale_file(source, self.root / "too-tall.png", scale=2.0,
                         method="nearest", max_dimension=3, max_output_pixels=256)
        with self.assertRaisesRegex(UpscaleError, "pixel budget"):
            upscale_file(source, self.root / "too-many-pixels.png", scale=2.0,
                         method="nearest", max_dimension=16, max_output_pixels=15)

    def test_animated_input_is_rejected(self) -> None:
        source = self.root / "animated.gif"
        first = Image.new("RGB", (2, 2), (255, 0, 0))
        second = Image.new("RGB", (2, 2), (0, 0, 255))
        first.save(source, save_all=True, append_images=[second], duration=100, loop=0)
        with self.assertRaisesRegex(UpscaleError, "animated or multi-page"):
            upscale_file(source, self.root / "animated.png", scale=2.0,
                         method="nearest", max_dimension=16, max_output_pixels=256)

    def test_symlink_input_is_rejected(self) -> None:
        source = self._image()
        alias = self.root / "alias.png"
        alias.symlink_to(source)
        with self.assertRaisesRegex(UpscaleError, "non-symlink"):
            upscale_file(alias, self.root / "alias-output.png", scale=2.0,
                         method="nearest", max_dimension=16, max_output_pixels=256)


if __name__ == "__main__":
    unittest.main()
