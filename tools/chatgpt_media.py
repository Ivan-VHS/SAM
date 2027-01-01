#!/usr/bin/env python3
"""Prepare ChatGPT GIF/video prompts and validate or assemble local media.

This tool is deliberately provider-neutral: it does not call ChatGPT, upload files,
or depend on the retired Sora video API. ChatGPT creates the creative material;
this utility prepares precise prompts and handles local, auditable delivery.
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

SCHEMA_VERSION = 1
FRAME_RE = re.compile(r"^frame_(\d{4})\.png$")
RATIO_RE = re.compile(r"^\d{1,4}:\d{1,4}$")
VIDEO_FORMATS = {"mp4", "webm"}


def load_profile(path: Path) -> dict[str, Any]:
    try:
        profile = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"Cannot read profile {path}: {exc}") from exc
    errors = validate_profile(profile)
    if errors:
        raise ValueError("Invalid profile: " + "; ".join(errors))
    return profile


def validate_profile(profile: Any) -> list[str]:
    errors: list[str] = []
    if not isinstance(profile, dict):
        return ["profile must be a JSON object"]
    if profile.get("schema_version") != SCHEMA_VERSION:
        errors.append(f"schema_version must be {SCHEMA_VERSION}")
    for key in ("project", "role"):
        if not isinstance(profile.get(key), str) or not profile[key].strip():
            errors.append(f"{key} must be a non-empty string")
    for key in ("asset_domains", "continuity_locks", "quality_gates"):
        value = profile.get(key)
        if not isinstance(value, list) or not value or not all(
            isinstance(item, str) and item.strip() for item in value
        ):
            errors.append(f"{key} must be a non-empty array of strings")
    generation = profile.get("generation")
    if not isinstance(generation, dict):
        errors.append("generation must be an object")
        return errors
    for kind in ("gif", "video"):
        spec = generation.get(kind)
        if not isinstance(spec, dict):
            errors.append(f"generation.{kind} must be an object")
            continue
        maximum = spec.get("max_duration_seconds")
        default = spec.get("default_duration_seconds")
        fps = spec.get("default_fps")
        ratio = spec.get("default_aspect_ratio")
        ratios = spec.get("aspect_ratios")
        if not isinstance(maximum, int) or maximum < 1:
            errors.append(f"generation.{kind}.max_duration_seconds must be a positive integer")
        if not isinstance(default, int) or default < 1 or (
            isinstance(maximum, int) and default > maximum
        ):
            errors.append(f"generation.{kind}.default_duration_seconds is out of range")
        if not isinstance(fps, int) or not 1 <= fps <= 60:
            errors.append(f"generation.{kind}.default_fps must be between 1 and 60")
        if not isinstance(ratio, str) or not RATIO_RE.fullmatch(ratio):
            errors.append(f"generation.{kind}.default_aspect_ratio is invalid")
        if not isinstance(ratios, list) or not ratios or any(
            not isinstance(value, str) or not RATIO_RE.fullmatch(value) for value in ratios
        ):
            errors.append(f"generation.{kind}.aspect_ratios must contain valid W:H ratios")
        elif isinstance(ratio, str) and ratio not in ratios:
            errors.append(f"generation.{kind}.default_aspect_ratio must be listed in aspect_ratios")
    limits = profile.get("limits", {})
    if not isinstance(limits, dict):
        errors.append("limits must be an object")
    else:
        for key in ("max_frames", "max_dimension", "max_output_bytes"):
            value = limits.get(key)
            if not isinstance(value, int) or value < 1:
                errors.append(f"limits.{key} must be a positive integer")
    return errors


def build_prompt(
    profile: dict[str, Any],
    kind: str,
    brief: str,
    aspect_ratio: str | None = None,
    duration: int | None = None,
    style: str | None = None,
) -> str:
    if kind not in {"gif", "video"}:
        raise ValueError("kind must be 'gif' or 'video'")
    if not brief.strip():
        raise ValueError("brief must not be empty")
    spec = profile["generation"][kind]
    ratio = aspect_ratio or spec["default_aspect_ratio"]
    seconds = spec["default_duration_seconds"] if duration is None else duration
    if ratio not in spec["aspect_ratios"]:
        raise ValueError(
            f"Unsupported aspect ratio {ratio!r}; choose one of: "
            + ", ".join(spec["aspect_ratios"])
        )
    if isinstance(seconds, bool) or not isinstance(seconds, int) or not 1 <= seconds <= spec["max_duration_seconds"]:
        raise ValueError(
            f"duration must be an integer from 1 to {spec['max_duration_seconds']} seconds"
        )

    domains = "\n".join(f"- {item}" for item in profile["asset_domains"])
    locks = "\n".join(f"- {item}" for item in profile["continuity_locks"])
    gates = "\n".join(f"- {item}" for item in profile["quality_gates"])
    style_line = f"\nRequested art direction: {style.strip()}." if style and style.strip() else ""
    output_type = "seamless looping animated GIF" if kind == "gif" else "short-form video production pack"
    lines = [
        f"# ChatGPT generation brief — {profile['project']}",
        "",
        f"Create a {output_type} for **{profile['project']}**.",
        f"Project role: {profile['role']}.",
        f"Creative brief: {brief.strip()}",
        f"Target canvas: {ratio}; target duration: {seconds} seconds; target frame rate: {spec['default_fps']} fps.",
        style_line,
        "",
        "## Project-specific visual domain",
        domains,
        "",
        "## Continuity locks — do not drift between frames or shots",
        locks,
        "",
        "## Quality gates",
        gates,
        "",
    ]
    if kind == "gif":
        lines.extend([
            "## GIF generation instructions",
            "- Use one clear, readable action with a stable subject, scene, palette and camera.",
            "- Make the final pose flow naturally into the first pose; the loop must be seamless.",
            "- Keep motion smooth and intentional. Avoid flicker, morphing identity, accidental extra limbs, camera jumps and changing background details.",
            "- Keep the most important subject inside the safe area throughout the loop.",
            "- Return the actual animated GIF when GIF creation is available in this ChatGPT account.",
            "- If GIF creation is unavailable, return a numbered frame/keyframe plan and say clearly that no GIF file was rendered.",
        ])
    else:
        lines.extend([
            "## Video planning and generation instructions",
            "- Return a concise visual bible, then a shot list with start/end times, camera, subject action, lighting, transition and a separate generation prompt for each shot.",
            "- Include one keyframe prompt per shot and explicit continuity anchors for characters, props, wardrobe, setting and color.",
            "- Keep motion physically coherent; specify direction, pace, camera movement and what must remain still.",
            "- Include an edit plan with transitions, pacing, framing and final quality-control checks.",
            "- Generate a playable video only when an actual video-generation tool is available and returns a media file.",
            "- Otherwise provide the shot/keyframe pack for an authorized renderer and state clearly that no MP4/WebM has been rendered.",
        ])
    lines.extend([
        "",
        "## Truthfulness and delivery",
        "- Do not invent project features, visual assets, benchmark results, engine capabilities or completed renders.",
        "- Separate generated concepts, reference stills, rendered files and verified deliverables.",
        "- Do not imitate a real person's identity or a protected brand/logo unless the request and rights permit it.",
        "- Return a short QC checklist alongside the deliverable or production pack.",
        "",
    ])
    return "\n".join(line for line in lines if line is not None).strip() + "\n"


def _safe_relative_path(value: Any) -> bool:
    if not isinstance(value, str) or not value.strip():
        return False
    path = Path(value)
    return not path.is_absolute() and ".." not in path.parts and value not in {".", ""}


def validate_manifest(
    profile: dict[str, Any],
    manifest: Any,
    check_files: bool = False,
    base_dir: Path | None = None,
) -> list[str]:
    errors: list[str] = []
    if not isinstance(manifest, dict):
        return ["manifest must be a JSON object"]
    if manifest.get("schema_version") != SCHEMA_VERSION:
        errors.append(f"schema_version must be {SCHEMA_VERSION}")
    if manifest.get("project") != profile["project"]:
        errors.append(f"project must equal {profile['project']!r}")
    kind = manifest.get("media_type")
    if kind not in {"gif", "video"}:
        errors.append("media_type must be 'gif' or 'video'")
        return errors
    if not isinstance(manifest.get("title"), str) or not manifest["title"].strip():
        errors.append("title must be a non-empty string")
    if not isinstance(manifest.get("prompt"), str) or not manifest["prompt"].strip():
        errors.append("prompt must be a non-empty string")
    outputs = manifest.get("outputs")
    if not isinstance(outputs, list) or not outputs:
        errors.append("outputs must be a non-empty array")
        return errors

    spec = profile["generation"][kind]
    limits = profile["limits"]
    for index, output in enumerate(outputs):
        prefix = f"outputs[{index}]"
        if not isinstance(output, dict):
            errors.append(f"{prefix} must be an object")
            continue
        path_value = output.get("path")
        if not _safe_relative_path(path_value):
            errors.append(f"{prefix}.path must be a safe relative path without '..'")
        expected_formats = {"gif"} if kind == "gif" else VIDEO_FORMATS
        file_format = output.get("format")
        if file_format not in expected_formats:
            errors.append(f"{prefix}.format must be one of {sorted(expected_formats)}")
        width, height = output.get("width"), output.get("height")
        if any(isinstance(v, bool) or not isinstance(v, int) or not 1 <= v <= limits["max_dimension"] for v in (width, height)):
            errors.append(f"{prefix}.width and height must be integers within the profile dimension limit")
        elif width * height > limits["max_dimension"] * limits["max_dimension"]:
            errors.append(f"{prefix} pixel dimensions exceed the profile limit")
        duration = output.get("duration_seconds")
        if isinstance(duration, bool) or not isinstance(duration, (int, float)) or not 0 < duration <= spec["max_duration_seconds"]:
            errors.append(f"{prefix}.duration_seconds is outside the profile limit")
        fps = output.get("fps")
        if isinstance(fps, bool) or not isinstance(fps, (int, float)) or not 1 <= fps <= 60:
            errors.append(f"{prefix}.fps must be between 1 and 60")
        if kind == "gif" and output.get("loop") is not True:
            errors.append(f"{prefix}.loop must be true for a looping GIF")
        if check_files and _safe_relative_path(path_value):
            root = (base_dir or Path.cwd()).resolve()
            candidate_raw = root / path_value
            if candidate_raw.is_symlink():
                errors.append(f"{prefix}.path must not be a symbolic link")
                continue
            candidate = candidate_raw.resolve()
            try:
                candidate.relative_to(root)
            except ValueError:
                errors.append(f"{prefix}.path escapes the manifest directory")
                continue
            if candidate.is_symlink() or not candidate.is_file():
                errors.append(f"{prefix}.path does not point to a regular local file")
            else:
                size = candidate.stat().st_size
                if size <= 0:
                    errors.append(f"{prefix}.path is empty")
                if size > limits["max_output_bytes"]:
                    errors.append(f"{prefix}.path exceeds max_output_bytes")
                suffix = candidate.suffix.lower().lstrip(".")
                if file_format in expected_formats and suffix != file_format:
                    errors.append(f"{prefix}.path extension must match format {file_format!r}")
    return errors


def _parse_size(value: str) -> tuple[int, int]:
    match = re.fullmatch(r"(\d{2,4})x(\d{2,4})", value)
    if not match:
        raise ValueError("size must use WIDTHxHEIGHT, for example 720x720")
    width, height = int(match.group(1)), int(match.group(2))
    if width > 4096 or height > 4096 or width < 64 or height < 64:
        raise ValueError("width and height must each be between 64 and 4096")
    if width % 2 or height % 2:
        raise ValueError("width and height must be even numbers for predictable video encoding")
    return width, height


def assemble_frames(
    frames_dir: Path,
    kind: str,
    output: Path,
    fps: int = 12,
    size: str = "720x720",
    overwrite: bool = False,
) -> Path:
    if kind not in {"gif", "video"}:
        raise ValueError("kind must be 'gif' or 'video'")
    if isinstance(fps, bool) or not isinstance(fps, int) or not 1 <= fps <= 60:
        raise ValueError("fps must be an integer from 1 to 60")
    width, height = _parse_size(size)
    frames_dir = Path(frames_dir).absolute()
    if frames_dir.is_symlink():
        raise ValueError("frames-dir must not be a symbolic link")
    frames_dir = frames_dir.resolve()
    if not frames_dir.is_dir():
        raise ValueError("frames-dir must be a real local directory")
    indexed: list[tuple[int, Path]] = []
    for path in frames_dir.iterdir():
        match = FRAME_RE.fullmatch(path.name)
        if match:
            if path.is_symlink() or not path.is_file():
                raise ValueError(f"frame is not a regular file: {path.name}")
            indexed.append((int(match.group(1)), path))
    indexed.sort(key=lambda item: item[0])
    if len(indexed) < 2:
        raise ValueError("at least two PNG frames are required (frame_0001.png, frame_0002.png, ...)")
    if len(indexed) > 2400:
        raise ValueError("frame count exceeds the hard limit of 2400")
    numbers = [number for number, _ in indexed]
    if numbers != list(range(1, len(numbers) + 1)):
        raise ValueError("frame numbers must be contiguous and start at 0001")

    output = Path(output).absolute()
    if output.is_symlink():
        raise ValueError("refusing to write through a symbolic link")
    output = output.resolve()
    expected_suffix = ".gif" if kind == "gif" else ".mp4"
    if output.suffix.lower() != expected_suffix:
        raise ValueError(f"{kind} output must use the {expected_suffix} extension")
    if output.is_symlink():
        raise ValueError("refusing to overwrite a symbolic link")
    if output.exists() and not overwrite:
        raise FileExistsError(f"output already exists: {output} (use --overwrite to replace it)")
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        raise RuntimeError("ffmpeg was not found on PATH")
    output.parent.mkdir(parents=True, exist_ok=True)
    pattern = str(frames_dir / "frame_%04d.png")
    scale = (
        f"scale={width}:{height}:force_original_aspect_ratio=decrease:flags=lanczos,"
        f"pad={width}:{height}:(ow-iw)/2:(oh-ih)/2"
    )
    command = [ffmpeg, "-hide_banner", "-loglevel", "error"]
    command += ["-y" if overwrite else "-n", "-framerate", str(fps), "-start_number", "1", "-i", pattern]
    if kind == "gif":
        filter_graph = (
            f"[0:v]{scale},fps={fps},split[a][b];"
            "[a]palettegen=max_colors=128[p];"
            "[b][p]paletteuse=dither=sierra2_4a"
        )
        command += ["-filter_complex", filter_graph, "-loop", "0", str(output)]
    else:
        command += [
            "-vf", f"{scale},fps={fps}", "-c:v", "libx264", "-crf", "18",
            "-preset", "medium", "-pix_fmt", "yuv420p", "-movflags", "+faststart",
            "-an", str(output),
        ]
    completed = subprocess.run(command, capture_output=True, text=True, timeout=600, check=False)
    if completed.returncode != 0:
        message = completed.stderr.strip() or f"ffmpeg exited with status {completed.returncode}"
        raise RuntimeError(message)
    if not output.is_file() or output.stat().st_size <= 0:
        raise RuntimeError("ffmpeg finished without creating a non-empty output file")
    return output


def run_self_tests(profile: dict[str, Any]) -> None:
    gif_prompt = build_prompt(profile, "gif", "Show the product mascot waving.")
    assert "seamless" in gif_prompt.lower()
    assert "continuity" in gif_prompt.lower()
    video_prompt = build_prompt(profile, "video", "Explain the project workflow.")
    assert "shot list" in video_prompt.lower()
    assert "only when" in video_prompt.lower()
    valid = {
        "schema_version": 1,
        "project": profile["project"],
        "media_type": "gif",
        "title": "Self test",
        "prompt": "A simple loop.",
        "outputs": [{
            "path": "out/demo.gif", "format": "gif", "width": 320, "height": 320,
            "duration_seconds": 3, "fps": 12, "loop": True,
        }],
    }
    assert validate_manifest(profile, valid) == []
    unsafe = json.loads(json.dumps(valid))
    unsafe["outputs"][0]["path"] = "../outside.gif"
    assert any("safe relative path" in error for error in validate_manifest(profile, unsafe))
    bad_project = json.loads(json.dumps(valid))
    bad_project["project"] = "another-project"
    assert any("project must equal" in error for error in validate_manifest(profile, bad_project))
    print("ChatGPT media pipeline self-tests: PASS")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Prepare ChatGPT GIF/video prompts and process local frame sequences.")
    subparsers = parser.add_subparsers(dest="command", required=True)

    prompt_parser = subparsers.add_parser("prompt", help="build a project-aware ChatGPT generation prompt")
    prompt_parser.add_argument("--profile", type=Path, required=True)
    prompt_parser.add_argument("--kind", choices=("gif", "video"), required=True)
    prompt_parser.add_argument("--brief", required=True)
    prompt_parser.add_argument("--aspect-ratio")
    prompt_parser.add_argument("--duration", type=int)
    prompt_parser.add_argument("--style")
    prompt_parser.add_argument("--output", type=Path)

    validate_parser = subparsers.add_parser("validate", help="validate a generated media manifest")
    validate_parser.add_argument("--profile", type=Path, required=True)
    validate_parser.add_argument("--manifest", type=Path, required=True)
    validate_parser.add_argument("--check-files", action="store_true")

    assemble_parser = subparsers.add_parser("assemble", help="assemble numbered PNG frames into a GIF or silent MP4")
    assemble_parser.add_argument("--frames-dir", type=Path, required=True)
    assemble_parser.add_argument("--kind", choices=("gif", "video"), required=True)
    assemble_parser.add_argument("--output", type=Path, required=True)
    assemble_parser.add_argument("--fps", type=int, default=12)
    assemble_parser.add_argument("--size", default="720x720")
    assemble_parser.add_argument("--overwrite", action="store_true")

    test_parser = subparsers.add_parser("self-test", help="run dependency-free prompt and manifest tests")
    test_parser.add_argument("--profile", type=Path, required=True)

    args = parser.parse_args(argv)
    try:
        if args.command == "prompt":
            profile = load_profile(args.profile)
            result = build_prompt(profile, args.kind, args.brief, args.aspect_ratio, args.duration, args.style)
            if args.output:
                args.output.parent.mkdir(parents=True, exist_ok=True)
                args.output.write_text(result, encoding="utf-8")
                print(f"Prompt written to {args.output}")
            else:
                print(result, end="")
        elif args.command == "validate":
            profile = load_profile(args.profile)
            try:
                manifest = json.loads(args.manifest.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError) as exc:
                raise ValueError(f"Cannot read manifest {args.manifest}: {exc}") from exc
            errors = validate_manifest(profile, manifest, args.check_files, args.manifest.parent)
            if errors:
                print("\n".join(f"ERROR: {error}" for error in errors), file=sys.stderr)
                return 2
            print("Media manifest: PASS")
        elif args.command == "assemble":
            result = assemble_frames(args.frames_dir, args.kind, args.output, args.fps, args.size, args.overwrite)
            print(f"Media assembled: {result}")
        elif args.command == "self-test":
            run_self_tests(load_profile(args.profile))
        return 0
    except (ValueError, RuntimeError, FileExistsError, subprocess.TimeoutExpired) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
