#!/usr/bin/env python3
"""Polyglot Fabric readiness coordinator.

The coordinator probes executable paths only. It does not invoke compilers,
interpreters, package managers, language servers or project code. Actual builds
and conformance tests remain in the language-specific CI workflows.
"""
from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import shutil
import sys
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "polyglot-fabric.v1.json"
SCHEMA = "ivhs.polyglot-fabric.v1"

# Ordered alternatives; only PATH lookup is performed.
TOOLCHAINS: dict[str, tuple[str, ...]] = {
    "c": ("clang", "gcc", "cc"),
    "cpp": ("clang++", "g++", "c++"),
    "cmake": ("cmake",),
    "python": ("python3", "python"),
    # Avoid "reaper": on desktop systems it may resolve to the REAPER DAW,
    # which is not the Reaper language runtime or compiler.
    "reaper-cli": ("reaper-cli", "reaper-lang"),
    "rustc": ("rustc",),
    "cargo": ("cargo",),
    "go": ("go",),
    "node": ("node",),
    "npm": ("npm",),
    "bash": ("bash",),
    "php": ("php",),
    "lua": ("lua",),
    "erlang": ("erl", "erlc"),
    "sqlite3": ("sqlite3",),
    "dotnet": ("dotnet",),
    "java": ("java",),
    "kotlinc": ("kotlinc",),
    "swift": ("swift",),
    "ghc": ("ghc",),
    "zig": ("zig",),
}


class FabricError(ValueError):
    """Invalid Polyglot Fabric manifest or report."""


def load_manifest() -> dict[str, Any]:
    try:
        value = json.loads(MANIFEST.read_text(encoding="utf-8"))
    except OSError as error:
        raise FabricError(f"cannot read {MANIFEST}: {error}") from error
    except json.JSONDecodeError as error:
        raise FabricError(f"invalid JSON in {MANIFEST}: {error}") from error

    if not isinstance(value, dict) or value.get("schema") != SCHEMA:
        raise FabricError(f"manifest must use schema {SCHEMA}")
    if not isinstance(value.get("repository"), str) or not value["repository"].startswith("Ivan-VHS/"):
        raise FabricError("repository must be an Ivan-VHS/<name> identifier")

    surfaces = value.get("surfaces")
    if not isinstance(surfaces, list) or not surfaces:
        raise FabricError("surfaces must be a non-empty array")

    seen: set[str] = set()
    for item in surfaces:
        if not isinstance(item, dict):
            raise FabricError("each surface must be an object")
        surface_id = item.get("id")
        if not isinstance(surface_id, str) or not surface_id or surface_id in seen:
            raise FabricError("surface ids must be non-empty and unique")
        seen.add(surface_id)
        if not isinstance(item.get("language"), str) or not item["language"]:
            raise FabricError(f"{surface_id}: language is required")
        if not isinstance(item.get("toolchains"), list):
            raise FabricError(f"{surface_id}: toolchains must be an array")
        unknown = [name for name in item["toolchains"] if name not in TOOLCHAINS]
        if unknown:
            raise FabricError(f"{surface_id}: unknown toolchain ids: {', '.join(unknown)}")
    return value


def inspect_toolchain(tool_id: str) -> dict[str, Any]:
    candidates = TOOLCHAINS[tool_id]
    for candidate in candidates:
        located = shutil.which(candidate)
        if not located:
            continue
        path = Path(located).resolve(strict=False)
        try:
            usable = path.is_file() and os.access(path, os.X_OK)
        except OSError:
            usable = False
        if usable:
            return {
                "id": tool_id,
                "available": True,
                "executable": candidate,
                "path": str(path),
                "probe": "read-only-path-lookup",
            }
    return {
        "id": tool_id,
        "available": False,
        "executable": None,
        "path": None,
        "candidates": list(candidates),
        "probe": "read-only-path-lookup",
    }


def build_report(manifest: dict[str, Any]) -> dict[str, Any]:
    used = sorted({name for surface in manifest["surfaces"] for name in surface["toolchains"]})
    workers = max(1, min(len(used) or 1, os.cpu_count() or 1))
    with ThreadPoolExecutor(max_workers=workers, thread_name_prefix="polyglot-probe") as pool:
        tool_results = list(pool.map(inspect_toolchain, used))

    tool_by_id = {item["id"]: item for item in tool_results}
    surfaces = []
    for surface in manifest["surfaces"]:
        ids = surface["toolchains"]
        ready = [name for name in ids if tool_by_id[name]["available"]]
        missing = [name for name in ids if not tool_by_id[name]["available"]]
        if not ids:
            state = "metadata-only" if surface.get("execution") in ("none", "data-only") else "adapter-gated"
        elif not missing:
            state = "toolchain-ready"
        elif ready:
            state = "partial"
        else:
            state = "toolchain-unavailable"
        surfaces.append({
            "id": surface["id"],
            "language": surface["language"],
            "maturity": surface.get("maturity", "unspecified"),
            "execution": surface.get("execution", "unspecified"),
            "state": state,
            "available_toolchains": ready,
            "missing_toolchains": missing,
        })

    return {
        "schema": "ivhs.polyglot-fabric-report.v1",
        "repository": manifest["repository"],
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "mode": "parallel-readiness-probe",
        "discovery": "read-only-path-lookup",
        "automatic_install": False,
        "automatic_code_execution": False,
        "toolchains": tool_results,
        "surfaces": surfaces,
        "summary": {
            "surface_count": len(surfaces),
            "toolchain_count": len(tool_results),
            "ready_surfaces": sum(item["state"] == "toolchain-ready" for item in surfaces),
            "partial_surfaces": sum(item["state"] == "partial" for item in surfaces),
            "unavailable_surfaces": sum(item["state"] == "toolchain-unavailable" for item in surfaces),
            "metadata_only_surfaces": sum(item["state"] == "metadata-only" for item in surfaces),
            "adapter_gated_surfaces": sum(item["state"] == "adapter-gated" for item in surfaces),
        },
    }


def render_markdown(report: dict[str, Any]) -> str:
    rows = [
        "| Language surface | State | Ready toolchains | Missing toolchains |",
        "|---|---|---|---|",
    ]
    for item in report["surfaces"]:
        rows.append(
            f"| {item['language']} | {item['state']} | "
            f"{', '.join(item['available_toolchains']) or '—'} | "
            f"{', '.join(item['missing_toolchains']) or '—'} |"
        )
    summary = report["summary"]
    return (
        f"## Polyglot Fabric — {report['repository']}\n\n"
        f"Read-only PATH probes, parallelized across {summary['toolchain_count']} toolchain(s). "
        "This checks tool availability, not adapter conformance or language execution.\n\n"
        + "\n".join(rows)
        + "\n"
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Inspect all declared language toolchains in parallel.")
    parser.add_argument("command", choices=("doctor",), help="run a read-only parallel toolchain readiness check")
    parser.add_argument("--output", type=Path, help="write the JSON report to this path")
    parser.add_argument("--strict", action="store_true", help="return failure when any declared toolchain is missing")
    args = parser.parse_args(argv)

    try:
        manifest = load_manifest()
        report = build_report(manifest)
        encoded = json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False) + "\n"
        if args.output:
            destination = args.output if args.output.is_absolute() else ROOT / args.output
            destination.parent.mkdir(parents=True, exist_ok=True)
            destination.write_text(encoded, encoding="utf-8", newline="\n")
        else:
            print(encoded, end="")

        summary_file = os.environ.get("GITHUB_STEP_SUMMARY")
        if summary_file:
            with open(summary_file, "a", encoding="utf-8", newline="\n") as stream:
                stream.write(render_markdown(report))
                stream.write("\n")

        summary = report["summary"]
        print(
            f"Polyglot Fabric: {summary['ready_surfaces']} ready, "
            f"{summary['partial_surfaces']} partial, "
            f"{summary['unavailable_surfaces']} unavailable, "
            f"{summary['metadata_only_surfaces']} metadata-only, "
            f"{summary['adapter_gated_surfaces']} adapter-gated."
        )
        has_missing = any(not item["available"] for item in report["toolchains"])
        return 1 if args.strict and has_missing else 0
    except (FabricError, OSError, TypeError, ValueError) as error:
        print(f"polyglot-fabric: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
