#!/usr/bin/env python3
"""Bounded, offline image upscaling for the VHS Upscale Fabric."""
from __future__ import annotations

import argparse
import json
import math
import os
from pathlib import Path
import tempfile
from typing import Any

try:
    from PIL import Image, ImageOps
except ImportError:  # Keep the rest of the repository independent from Pillow.
    Image = None
    ImageOps = None

RESAMPLERS = {
    "nearest": "NEAREST",
    "bilinear": "BILINEAR",
    "bicubic": "BICUBIC",
    "lanczos": "LANCZOS",
}
FORMATS = {
    ".png": "PNG",
    ".jpg": "JPEG",
    ".jpeg": "JPEG",
    ".webp": "WEBP",
    ".bmp": "BMP",
    ".tif": "TIFF",
    ".tiff": "TIFF",
}


class UpscaleError(ValueError):
    """A rejected input or resource-limit violation."""


def load_profile() -> dict[str, Any]:
    profile_path = Path(__file__).resolve().parents[1] / "upscaling" / "profile.v1.json"
    try:
        data = json.loads(profile_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise UpscaleError(f"cannot read the Upscale Fabric profile: {exc}") from exc
    if not isinstance(data, dict) or data.get("schema") != "vhs.upscaling.profile.v1":
        raise UpscaleError("unsupported or missing upscaling profile schema")

    required_text = ("profile_id", "project", "purpose", "integration",
                     "entrypoint", "default_method", "source_policy", "output_policy")
    if any(not isinstance(data.get(key), str) or not data[key].strip()
           for key in required_text):
        raise UpscaleError("profile is missing a required non-empty text field")
    if data["source_policy"] != "read-only":
        raise UpscaleError("profile must keep source assets read-only")

    def bounded_number(key: str, minimum: float, maximum: float) -> float:
        value = data.get(key)
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise UpscaleError(f"profile field {key} must be numeric")
        number = float(value)
        if not math.isfinite(number) or not minimum < number <= maximum:
            raise UpscaleError(f"profile field {key} is outside its allowed range")
        return number

    bounded_number("default_scale", 1.0, 8.0)
    bounded_number("max_scale", 1.0, 8.0)
    if data["default_scale"] > data["max_scale"]:
        raise UpscaleError("profile default_scale cannot exceed max_scale")
    for key, ceiling in (("max_dimension", 32768), ("max_output_pixels", 100_000_000)):
        value = data.get(key)
        if isinstance(value, bool) or not isinstance(value, int) or not 1 <= value <= ceiling:
            raise UpscaleError(f"profile field {key} must be an integer between 1 and {ceiling}")

    methods = data.get("supported_methods")
    if (not isinstance(methods, list) or not methods or
            any(not isinstance(value, str) or value not in RESAMPLERS for value in methods) or
            len(set(methods)) != len(methods) or data["default_method"] not in methods):
        raise UpscaleError("profile supported_methods/default_method is invalid")
    formats = data.get("supported_formats")
    known_formats = {suffix.lstrip(".") for suffix in FORMATS}
    if (not isinstance(formats, list) or not formats or
            any(not isinstance(value, str) or value not in known_formats for value in formats)):
        raise UpscaleError("profile supported_formats is invalid")
    targets = data.get("targets")
    if not isinstance(targets, list) or not targets or any(
        not isinstance(value, str) or not value.strip() for value in targets
    ):
        raise UpscaleError("profile targets must be a non-empty list of descriptions")
    return data


def _output_path(source: Path, scale: float, output_dir: Path | None,
                 source_root: Path | None) -> Path:
    suffix = f"{scale:g}".replace(".", "p")
    filename = f"{source.stem}@{suffix}x{source.suffix.lower()}"
    if output_dir is None:
        return source.with_name(filename)
    if source_root is not None:
        relative = source.relative_to(source_root)
        return (output_dir / relative).with_name(filename)
    return output_dir / filename


def upscale_file(source: Path, destination: Path, *, scale: float, method: str,
                 max_dimension: int, max_output_pixels: int, overwrite: bool = False) -> tuple[int, int]:
    if Image is None or ImageOps is None:
        raise UpscaleError("Pillow is required; install it with: python -m pip install -r tools/requirements-upscale.txt")
    if not math.isfinite(scale) or scale <= 1.0 or scale > 8.0:
        raise UpscaleError("scale must be finite and greater than 1.0, up to 8.0")
    if method not in RESAMPLERS:
        raise UpscaleError(f"unsupported method: {method}")
    if source.is_symlink() or not source.is_file():
        raise UpscaleError(f"input must be a regular, non-symlink file: {source}")
    source = source.resolve(strict=True)
    destination = destination.resolve()
    if source == destination:
        raise UpscaleError("source files are never overwritten in place")
    if destination.exists() and not overwrite:
        raise UpscaleError(f"output already exists (use --overwrite): {destination}")
    image_format = FORMATS.get(destination.suffix.lower())
    if image_format is None:
        raise UpscaleError(f"unsupported output extension: {destination.suffix}")

    try:
        with Image.open(source) as opened:
            if getattr(opened, "n_frames", 1) != 1:
                raise UpscaleError("animated or multi-page images must be split into frames first")
            width, height = opened.size
            if width <= 0 or height <= 0:
                raise UpscaleError("input image has invalid dimensions")
            if width > max_dimension or height > max_dimension or width * height > max_output_pixels:
                raise UpscaleError("input image exceeds the configured dimension or pixel budget")
            icc_profile = opened.info.get("icc_profile")
            oriented = ImageOps.exif_transpose(opened)
            has_alpha = oriented.mode in ("RGBA", "LA") or "transparency" in opened.info
            image = oriented.convert("RGBA" if has_alpha else "RGB")
            width, height = image.size
            new_width = max(width + 1, int(math.floor(width * scale + 0.5)))
            new_height = max(height + 1, int(math.floor(height * scale + 0.5)))
            if new_width > max_dimension or new_height > max_dimension:
                raise UpscaleError(f"output exceeds the {max_dimension}px dimension limit")
            if new_width * new_height > max_output_pixels:
                raise UpscaleError(f"output exceeds the {max_output_pixels:,}-pixel budget")
            resampling = getattr(Image.Resampling, RESAMPLERS[method])
            result = image.resize((new_width, new_height), resample=resampling)
    except UpscaleError:
        raise
    except (OSError, ValueError) as exc:
        raise UpscaleError(f"cannot decode image {source}: {exc}") from exc

    if image_format == "JPEG" and result.mode != "RGB":
        result = result.convert("RGB")
    destination.parent.mkdir(parents=True, exist_ok=True)
    options: dict[str, Any] = {}
    if icc_profile:
        options["icc_profile"] = icc_profile
    if image_format in ("JPEG", "WEBP"):
        options.update(quality=95, optimize=True)
        if image_format == "JPEG":
            options["subsampling"] = 0

    temporary: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            prefix=f".{destination.stem}.", suffix=destination.suffix,
            dir=destination.parent, delete=False,
        ) as handle:
            temporary = Path(handle.name)
        result.save(temporary, format=image_format, **options)
        if destination.exists() and not overwrite:
            raise UpscaleError(f"output appeared during processing: {destination}")
        os.replace(temporary, destination)
    except (OSError, ValueError) as exc:
        raise UpscaleError(f"cannot write output {destination}: {exc}") from exc
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)
    return new_width, new_height


def _self_test() -> None:
    if Image is None:
        raise UpscaleError("Pillow is required for the self-test")
    source = Image.new("RGBA", (2, 2))
    source.putdata([(255, 0, 0, 255), (0, 255, 0, 255),
                    (0, 0, 255, 255), (255, 255, 255, 0)])
    for name in RESAMPLERS:
        result = source.resize((8, 8), resample=getattr(Image.Resampling, RESAMPLERS[name]))
        if result.size != (8, 8) or result.mode != "RGBA":
            raise UpscaleError(f"{name} self-test failed")
    nearest = source.resize((4, 4), resample=Image.Resampling.NEAREST)
    if nearest.getpixel((0, 0)) != (255, 0, 0, 255):
        raise UpscaleError("nearest-neighbour pixel-art self-test failed")


def main() -> int:
    try:
        profile = load_profile()
        parser = argparse.ArgumentParser(description=profile.get("purpose", "Offline image upscaling"))
        parser.add_argument("inputs", nargs="*", type=Path, help="Image files or directories")
        parser.add_argument("--scale", type=float, default=float(profile.get("default_scale", 2.0)))
        parser.add_argument("--method", choices=tuple(RESAMPLERS),
                            default=profile.get("default_method", "lanczos"))
        parser.add_argument("--output", type=Path, help="Exact output path (one input file only)")
        parser.add_argument("--output-dir", type=Path, help="Output directory; preserves folder layout")
        parser.add_argument("--recursive", action="store_true", help="Read images inside input directories")
        parser.add_argument("--overwrite", action="store_true", help="Replace generated outputs, never inputs")
        parser.add_argument("--self-test", action="store_true", help="Run in-memory resampler checks")
        args = parser.parse_args()
        if args.self_test:
            _self_test()
            print("Upscale Fabric self-test: PASS")
            return 0
        if not args.inputs:
            parser.error("provide at least one image or use --self-test")
        maximum_scale = min(8.0, float(profile.get("max_scale", 4.0)))
        if not math.isfinite(args.scale) or not (1.0 < args.scale <= maximum_scale):
            raise UpscaleError(f"scale must be greater than 1.0 and no more than {maximum_scale:g}")
        method = args.method
        allowed = profile.get("supported_methods", list(RESAMPLERS))
        if method not in allowed:
            raise UpscaleError(f"method {method!r} is disabled by this repository profile")

        jobs: list[tuple[Path, Path | None]] = []
        for item in args.inputs:
            if item.is_symlink():
                raise UpscaleError(f"symlink inputs are not followed: {item}")
            if item.is_dir():
                if not args.recursive:
                    raise UpscaleError(f"directory input requires --recursive: {item}")
                root = item.resolve(strict=True)
                for candidate in sorted(root.rglob("*")):
                    if candidate.is_symlink() or not candidate.is_file():
                        continue
                    if candidate.suffix.lower() in FORMATS:
                        jobs.append((candidate, root))
            elif item.is_file():
                jobs.append((item, None))
            else:
                raise UpscaleError(f"input does not exist or is not a regular file: {item}")
        if not jobs:
            raise UpscaleError("no supported image files found")
        if args.output and (len(jobs) != 1 or jobs[0][1] is not None):
            raise UpscaleError("--output requires exactly one file input")
        if args.output_dir is None and any(root is not None for _, root in jobs):
            raise UpscaleError("directory inputs require --output-dir")
        max_dimension = min(32768, int(profile.get("max_dimension", 32768)))
        max_pixels = min(100_000_000, int(profile.get("max_output_pixels", 100_000_000)))
        for source, root in jobs:
            destination = args.output or _output_path(source, args.scale, args.output_dir, root)
            width, height = upscale_file(
                source, destination, scale=args.scale, method=method,
                max_dimension=max_dimension, max_output_pixels=max_pixels,
                overwrite=args.overwrite,
            )
            print(f"{source} -> {destination} ({width}x{height}, {method})")
        return 0
    except UpscaleError as exc:
        print(f"upscale-assets: error: {exc}")
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
