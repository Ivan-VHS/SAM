#!/usr/bin/env python3
"""Validate the canonical IVHS Triad 22 palette and its semantic contrast contract."""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

EXPECTED = (
    ("Pitch Black", "#0A0A0A", "anchor-dark"),
    ("Carbon Signal", "#141414", "anchor-dark"),
    ("Asphalt Core", "#1F1F1F", "anchor-dark"),
    ("Graphite Slate", "#2E2E2E", "anchor-dark"),
    ("Iron Fog", "#4A4A4A", "anchor-dark"),
    ("Steel Ash", "#737373", "anchor-dark"),
    ("Solar Punch", "#FFE600", "yellow"),
    ("Acid Volt", "#F7FF00", "yellow"),
    ("Amber Hazard", "#FFC400", "yellow"),
    ("Warm Ochre", "#E09F00", "yellow"),
    ("Bronze Rust", "#A66A00", "yellow"),
    ("Lemon Mist", "#FFF9B0", "yellow"),
    ("Pure Chalk", "#FFFFFF", "light"),
    ("Paper Snow", "#FAFAFA", "light"),
    ("Alabaster Card", "#F2F2F0", "light"),
    ("Warm Stone", "#E5E3DC", "light"),
    ("Silver Hairline", "#D4D4D4", "light"),
    ("Obsidian Ink", "#050505", "technical"),
    ("Mustard Gold", "#CCA000", "technical"),
    ("Sandstone Cream", "#F5EED6", "technical"),
    ("Charcoal Haze", "#3B3B3A", "technical"),
    ("Bright Ivory", "#FCFBF7", "technical"),
)

EXPECTED_THEMES = {
    "dark": {
        "page": "#050505", "surface": "#141414",
        "surfaceRaised": "#1F1F1F", "surfaceActive": "#2E2E2E",
        "text": "#FFFFFF", "textSecondary": "#F5EED6",
        "textMuted": "#D4D4D4", "border": "#4A4A4A",
        "accent": "#FFE600", "accentHover": "#E09F00",
        "accentSignal": "#F7FF00", "warning": "#FFC400",
        "warningText": "#0A0A0A", "selection": "#2E2E2E",
        "focus": "#F7FF00",
    },
    "light": {
        "page": "#FCFBF7", "surface": "#FFFFFF",
        "surfaceRaised": "#F2F2F0", "surfaceActive": "#FFF9B0",
        "text": "#0A0A0A", "textSecondary": "#2E2E2E",
        "textMuted": "#4A4A4A", "border": "#D4D4D4",
        "accent": "#FFE600", "accentHover": "#E09F00",
        "accentSignal": "#F7FF00", "warning": "#FFC400",
        "warningText": "#0A0A0A", "selection": "#FFF9B0",
        "focus": "#0A0A0A",
    },
}


def luminance(value: str) -> float:
    if not isinstance(value, str) or not re.fullmatch(r"#[0-9A-Fa-f]{6}", value):
        raise ValueError(f"invalid color token: {value!r}")
    channels = [int(value[index:index + 2], 16) / 255.0 for index in (1, 3, 5)]
    linear = [
        channel / 12.92 if channel <= 0.04045
        else ((channel + 0.055) / 1.055) ** 2.4
        for channel in channels
    ]
    return 0.2126 * linear[0] + 0.7152 * linear[1] + 0.0722 * linear[2]


def contrast_ratio(foreground: str, background: str) -> float:
    first, second = sorted((luminance(foreground), luminance(background)), reverse=True)
    return (first + 0.05) / (second + 0.05)


def main() -> int:
    source = Path(__file__).with_name("ivhs-color-system-v1.json")
    try:
        data = json.loads(source.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        print(f"IVHS_COLOR_SYSTEM: FAIL: {error}", file=sys.stderr)
        return 1

    failures: list[str] = []
    if data.get("schema_version") != "1.0.0" or data.get("system") != "IVHS Triad 22":
        failures.append("schema identity/version mismatch")

    palette = data.get("palette")
    if not isinstance(palette, list) or len(palette) != len(EXPECTED):
        failures.append("palette must contain exactly 22 entries")
    else:
        seen_names: set[str] = set()
        seen_hexes: set[str] = set()
        group_counts: dict[str, int] = {}
        for index, (entry, expected) in enumerate(zip(palette, EXPECTED, strict=True), start=1):
            name, color, group = expected
            actual = (entry.get("name"), entry.get("hex"), entry.get("group"))
            if entry.get("number") != index or actual != expected:
                failures.append(
                    f"entry {index:02d} must be {name} {color} [{group}], got {actual!r}"
                )
            if entry.get("name") in seen_names:
                failures.append(f"duplicate name at entry {index:02d}")
            if entry.get("hex") in seen_hexes:
                failures.append(f"duplicate hex at entry {index:02d}")
            seen_names.add(entry.get("name"))
            seen_hexes.add(entry.get("hex"))
            group_counts[group] = group_counts.get(group, 0) + 1
            try:
                luminance(entry.get("hex"))
            except (TypeError, ValueError) as error:
                failures.append(str(error))
        if group_counts != {"anchor-dark": 6, "yellow": 6, "light": 5, "technical": 5}:
            failures.append(f"unexpected group counts: {group_counts!r}")

    semantic = data.get("semantic", {})
    for mode_name, expected in EXPECTED_THEMES.items():
        actual = semantic.get(mode_name, {})
        for token, expected_value in expected.items():
            if actual.get(token) != expected_value:
                failures.append(
                    f"{mode_name}.{token} must be {expected_value}, got {actual.get(token)!r}"
                )

        pairs = (
            ("text", "page"),
            ("text", "surface"),
            ("textSecondary", "surface"),
            ("textMuted", "page"),
            ("warningText", "warning"),
            ("warningText", "accent"),
        )
        for foreground, background in pairs:
            try:
                ratio = contrast_ratio(actual[foreground], actual[background])
            except (KeyError, TypeError, ValueError) as error:
                failures.append(f"{mode_name} {foreground}/{background}: {error}")
                continue
            if ratio < 4.5:
                failures.append(
                    f"{mode_name} {foreground}/{background}: {ratio:.2f}:1 < 4.5:1"
                )

    composition = data.get("usage", {}).get("composition", {})
    expected_composition = {
        "lightSurfaces": "55-65%",
        "darkStructure": "20-30%",
        "yellowAccents": "5-15%",
    }
    if composition != expected_composition:
        failures.append(f"composition contract mismatch: {composition!r}")

    if failures:
        for failure in failures:
            print(f"IVHS_COLOR_SYSTEM: FAIL: {failure}", file=sys.stderr)
        return 1

    print("IVHS_COLOR_SYSTEM: PASS (exact 22-color palette, group counts, semantic tokens and WCAG AA pairs)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
