#!/usr/bin/env python3
"""Turn a creative brief into a structured, project-aware ChatGPT media prompt."""
from __future__ import annotations
import argparse
import json
from pathlib import Path
from typing import Any

MODALITIES = ("image", "gif", "video", "audio")


def build_prompt(profile: dict[str, Any], modality: str, brief: str,
                 extra: dict[str, str] | None = None) -> str:
    if modality not in profile.get("modalities", {}):
        raise ValueError(f"Unsupported or unconfigured modality: {modality}")
    extra = extra or {}
    sections = [
        f"PROJECT: {profile.get('project', 'Project')}",
        f"PRODUCTION INTENT: {profile.get('creative_focus', 'Create a production-ready asset.')}",
        f"MEDIA TYPE: {modality.upper()}",
        "CREATIVE BRIEF:\n" + brief.strip(),
        "PROJECT-SPECIFIC DIRECTION:\n" + profile.get("modality_directions", {}).get(
            modality, "Follow the brief and preserve project identity."
        ),
        "QUALITY DIRECTIVES:\n"
        "- Preserve identity, proportions, important details and spatial continuity.\n"
        "- Use deliberate composition, coherent perspective, controlled lighting and clean edges.\n"
        "- Do not add logos, labels, captions or watermarks unless requested.\n"
        "- Treat supplied references as constraints, not loose inspiration.",
        "DELIVERY TARGETS:\n" + json.dumps(profile["modalities"][modality], indent=2, ensure_ascii=False),
    ]
    labels = {
        "style": "STYLE", "composition": "COMPOSITION", "motion": "MOTION",
        "camera": "CAMERA", "lighting": "LIGHTING", "palette": "PALETTE",
        "audio": "AUDIO DESIGN", "avoid": "AVOID",
    }
    for key, label in labels.items():
        if extra.get(key, "").strip():
            sections.append(f"{label}:\n{extra[key].strip()}")
    review = {
        "image": "Check anatomy, object count, fine detail, text accuracy, edges and reference consistency.",
        "gif": "Use one readable action arc, stable framing and compatible first/last poses for a seamless loop; reject flicker and shape drift.",
        "video": "Define shot beats, subject position, camera movement and transitions; preserve wardrobe, props, light and geography across cuts.",
        "audio": "Keep transients clean, avoid clipping and low-frequency masking; separate stems and leave headroom where the workflow allows.",
    }
    sections.append("FINAL QUALITY REVIEW:\n" + review[modality] +
                    " Identify likely defects and correct them before delivery.")
    return "\n\n".join(sections)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--profile", default="media_generation/profile.v1.json")
    parser.add_argument("--modality", choices=MODALITIES, required=True)
    parser.add_argument("--brief", required=True)
    parser.add_argument("--output")
    for key in ("style", "composition", "motion", "camera", "lighting", "palette", "audio", "avoid"):
        parser.add_argument("--" + key, default="")
    args = parser.parse_args()
    profile = json.loads(Path(args.profile).read_text(encoding="utf-8"))
    extras = {key: getattr(args, key) for key in
              ("style", "composition", "motion", "camera", "lighting", "palette", "audio", "avoid")}
    prompt = build_prompt(profile, args.modality, args.brief, extras)
    if args.output:
        Path(args.output).write_text(prompt + "\n", encoding="utf-8")
    print(prompt)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
