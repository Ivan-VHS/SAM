#!/usr/bin/env python3
"""Validate generated-media provenance and measurable delivery constraints."""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import subprocess
import sys
import wave
from pathlib import Path
from typing import Any

MODALITIES = {"image", "gif", "video", "audio"}
REQUIRED = {"asset_id", "modality", "file", "provider", "model", "prompt",
            "created_at", "rights_note", "review_status", "sha256"}


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def probe(path: Path) -> dict[str, Any] | None:
    executable = shutil.which("ffprobe")
    if not executable:
        return None
    try:
        result = subprocess.run(
            [executable, "-v", "error", "-show_streams", "-show_format",
             "-of", "json", str(path)],
            check=True, capture_output=True, text=True, timeout=30,
        )
        return json.loads(result.stdout)
    except (OSError, subprocess.SubprocessError, json.JSONDecodeError):
        return None


def ratio(value: str | None) -> float | None:
    try:
        if not value or value in {"0/0", "N/A"}:
            return None
        left, right = value.split("/") if "/" in value else (value, "1")
        return float(left) / float(right) if float(right) else None
    except (ValueError, ZeroDivisionError):
        return None


def validate_profile(profile: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    if profile.get("schema_version") != 1:
        errors.append("profile.schema_version must be 1")
    if not profile.get("project"):
        errors.append("profile.project is required")
    policies = profile.get("modalities")
    if not isinstance(policies, dict):
        return errors + ["profile.modalities must be an object"]
    for modality in MODALITIES:
        if not isinstance(policies.get(modality), dict):
            errors.append(f"missing or invalid modality policy: {modality}")
    return errors


def inspect_media(path: Path, modality: str, policy: dict[str, Any]) -> tuple[dict[str, Any], list[str], list[str]]:
    facts: dict[str, Any] = {"bytes": path.stat().st_size, "extension": path.suffix.lower()}
    errors: list[str] = []
    warnings: list[str] = []
    metadata = probe(path)

    if modality in {"image", "gif"}:
        header = path.read_bytes()[:32]
        if modality == "gif" and header[:6] in {b"GIF87a", b"GIF89a"}:
            facts["width"] = int.from_bytes(header[6:8], "little")
            facts["height"] = int.from_bytes(header[8:10], "little")
        elif modality == "image" and header[:8] == b"\x89PNG\r\n\x1a\n":
            facts["width"] = int.from_bytes(header[16:20], "big")
            facts["height"] = int.from_bytes(header[20:24], "big")
        else:
            stream = next((s for s in (metadata or {}).get("streams", [])
                           if s.get("codec_type") == "video"), None)
            if stream:
                facts.update(width=stream.get("width"), height=stream.get("height"))
            else:
                warnings.append("ffprobe is needed to inspect this image format")
        if facts.get("width") and modality == "image":
            if max(facts["width"], facts["height"]) < int(policy.get("min_long_edge_px", 0)):
                errors.append("image long edge is below the project minimum")
        if facts.get("width") and modality == "gif":
            if min(facts["width"], facts["height"]) < int(policy.get("min_short_edge_px", 0)):
                errors.append("GIF short edge is below the project minimum")
        if modality == "gif":
            stream = next((s for s in (metadata or {}).get("streams", [])
                           if s.get("codec_type") == "video"), None)
            if stream:
                frames = int(stream.get("nb_frames") or 0)
                facts["frames"] = frames
                if frames and frames < int(policy.get("min_frames", 1)):
                    errors.append("GIF frame count is below the project minimum")
                if frames and frames > int(policy.get("max_frames", 10**9)):
                    errors.append("GIF frame count exceeds the project maximum")
            else:
                warnings.append("ffprobe is needed to verify GIF frame count")
        return facts, errors, warnings

    if metadata is None and modality == "audio" and path.suffix.lower() == ".wav":
        try:
            with wave.open(str(path), "rb") as audio:
                facts.update(sample_rate_hz=audio.getframerate(),
                             channels=audio.getnchannels(),
                             bit_depth=audio.getsampwidth() * 8)
        except (wave.Error, OSError):
            errors.append("WAV metadata could not be read")
    elif metadata is None:
        warnings.append("install FFmpeg/ffprobe for complete audio/video inspection")
    else:
        streams = metadata.get("streams", [])
        video = next((s for s in streams if s.get("codec_type") == "video"), None)
        audio = next((s for s in streams if s.get("codec_type") == "audio"), None)
        if video:
            facts.update(width=video.get("width"), height=video.get("height"),
                         fps=ratio(video.get("avg_frame_rate")),
                         video_codec=video.get("codec_name"))
        if audio:
            facts.update(sample_rate_hz=int(audio.get("sample_rate") or 0),
                         channels=int(audio.get("channels") or 0),
                         bit_depth=int(audio.get("bits_per_raw_sample") or audio.get("bits_per_sample") or 0),
                         audio_codec=audio.get("codec_name"))

    if modality == "video":
        if metadata is not None and not any(s.get("codec_type") == "video" for s in metadata.get("streams", [])):
            errors.append("video stream is missing")
        if policy.get("require_audio") and metadata is not None and not any(
            s.get("codec_type") == "audio" for s in metadata.get("streams", [])
        ):
            errors.append("required audio stream is missing")
        if facts.get("width") and (facts["width"] < int(policy.get("min_width_px", 0))
                                   or facts["height"] < int(policy.get("min_height_px", 0))):
            errors.append("video resolution is below the project minimum")
        if facts.get("fps") is not None and facts["fps"] < float(policy.get("min_fps", 0)):
            errors.append("video frame rate is below the project minimum")
    else:
        for field, minimum, message in (
            ("sample_rate_hz", "min_sample_rate_hz", "audio sample rate"),
            ("channels", "min_channels", "audio channel count"),
            ("bit_depth", "min_bit_depth", "audio bit depth"),
        ):
            if facts.get(field, 0) < int(policy.get(minimum, 0)):
                errors.append(f"{message} is below the project minimum")
    return facts, errors, warnings


def validate_manifest(manifest: dict[str, Any], root: Path, profile: dict[str, Any],
                      require_approved: bool = False) -> dict[str, Any]:
    errors: list[str] = []
    warnings: list[str] = []
    checked: list[dict[str, Any]] = []
    if manifest.get("schema_version") != 1:
        errors.append("manifest.schema_version must be 1")
    if not isinstance(manifest.get("assets"), list):
        return {"errors": errors + ["manifest.assets must be an array"], "warnings": warnings, "assets": checked}

    for index, asset in enumerate(manifest["assets"]):
        label = f"assets[{index}]"
        if not isinstance(asset, dict):
            errors.append(f"{label} must be an object")
            continue
        missing = REQUIRED - asset.keys()
        if missing:
            errors.append(f"{label} missing fields: {', '.join(sorted(missing))}")
            continue
        modality = asset["modality"]
        if modality not in MODALITIES:
            errors.append(f"{label} has unsupported modality")
            continue
        status = asset["review_status"]
        if status not in {"pending", "approved", "rejected"}:
            errors.append(f"{label} has invalid review_status")
        elif require_approved and status != "approved":
            errors.append(f"{label} has not passed human review")
        elif status == "pending":
            warnings.append(f"{label} is pending human review")
        if not str(asset["rights_note"]).strip():
            errors.append(f"{label} needs a rights/provenance note")

        relative = Path(str(asset["file"]))
        if relative.is_absolute() or ".." in relative.parts:
            errors.append(f"{label}.file must stay inside project root")
            continue
        path = (root / relative).resolve()
        try:
            path.relative_to(root.resolve())
        except ValueError:
            errors.append(f"{label}.file resolves outside project root")
            continue
        if not path.is_file():
            errors.append(f"{label}.file does not exist: {relative}")
            continue
        digest = sha256(path)
        if digest.lower() != str(asset["sha256"]).lower():
            errors.append(f"{label}.sha256 does not match file")
            continue
        facts, media_errors, media_warnings = inspect_media(
            path, modality, profile["modalities"].get(modality, {})
        )
        errors.extend(f"{label}: {item}" for item in media_errors)
        warnings.extend(f"{label}: {item}" for item in media_warnings)
        checked.append({"asset_id": asset["asset_id"], "file": str(relative),
                        "modality": modality, "sha256": digest, "facts": facts})
    return {"errors": errors, "warnings": warnings, "assets": checked}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--profile", default="media_generation/profile.v1.json")
    parser.add_argument("--manifest")
    parser.add_argument("--root", default=".")
    parser.add_argument("--require-approved", action="store_true")
    args = parser.parse_args(argv)
    root = Path(args.root).resolve()
    try:
        profile = json.loads((root / args.profile).read_text(encoding="utf-8"))
        errors = validate_profile(profile)
        warnings: list[str] = []
        checked: list[dict[str, Any]] = []
        if args.manifest:
            manifest = json.loads((root / args.manifest).read_text(encoding="utf-8"))
            result = validate_manifest(manifest, root, profile, args.require_approved)
            errors.extend(result["errors"])
            warnings.extend(result["warnings"])
            checked.extend(result["assets"])
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    print(json.dumps({"project": profile.get("project"), "status": "failed" if errors else "passed",
                      "checked_assets": checked, "warnings": warnings, "errors": errors},
                     indent=2, ensure_ascii=False))
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
