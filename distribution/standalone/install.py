#!/usr/bin/env python3
"""Install SAM's pinned GitHub workflow and optional module registrations."""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import tempfile
from pathlib import Path
from typing import Any

APP_ROOT = Path(__file__).resolve().parent
MANIFEST_PATH = APP_ROOT / "manifest.v1.json"
DEFAULT_MODULES = ("memento", "ynifed")
WORKFLOW_PATH = Path(".github/workflows/sam-ecosystem.yml")
MODULES_PATH = Path(".sam/modules.v1.json")
REPOSITORY = "Ivan-VHS/SAM"


def load_manifest() -> dict[str, Any]:
    try:
        value = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"cannot load SAM application manifest: {exc}") from exc
    if not isinstance(value, dict) or value.get("schema") != "sam.standalone-app.v1":
        raise ValueError("unsupported SAM application manifest")
    if not isinstance(value.get("modules"), list):
        raise ValueError("application manifest must contain a modules array")
    return value


def validate_commit_ref(value: str) -> str:
    if not isinstance(value, str) or not re.fullmatch(r"(?:[0-9a-f]{40}|[0-9a-f]{64})", value):
        raise ValueError("control-plane ref must be a full lowercase SHA-1 or SHA-256 commit id")
    return value


def render_workflow(repository: str, ref: str) -> str:
    if repository != REPOSITORY:
        raise ValueError("unexpected control-plane repository")
    ref = validate_commit_ref(ref)
    return "\n".join([
        "name: SAM Ecosystem Gate",
        "",
        "on:",
        "  push:",
        "  pull_request:",
        "  workflow_dispatch:",
        "",
        "permissions:",
        "  contents: read",
        "",
        "concurrency:",
        "  group: sam-ecosystem-${{ github.workflow }}-${{ github.ref }}",
        "  cancel-in-progress: true",
        "",
        "jobs:",
        "  sam-contract:",
        "    name: SAM / Repository Contract",
        "    uses: Ivan-VHS/SAM/.github/workflows/reusable-ecosystem-contract.yml@" + ref,
        "    with:",
        "      control-plane-ref: " + ref,
        "    permissions:",
        "      contents: read",
        ""
    ])


def build_module_registry(manifest: dict[str, Any], selected: set[str]) -> dict[str, Any]:
    modules = []
    known: set[str] = set()
    for item in manifest["modules"]:
        if not isinstance(item, dict):
            raise ValueError("module manifest entries must be objects")
        module_id = item.get("id")
        if not isinstance(module_id, str) or not module_id:
            raise ValueError("every module requires a stable id")
        known.add(module_id)
        if module_id in selected:
            modules.append({
                "id": module_id,
                "name": item["name"],
                "source_repository": item["source_repository"],
                "role": item["role"],
                "runtime_status": item["runtime_status"],
                "activation": item["activation"],
                "registered": True,
                "enabled": False,
                "safety": item.get("safety", []),
                "sam_surfaces": item.get("sam_surfaces", [])
            })
    unknown = selected - known
    if unknown:
        raise ValueError("unknown modules: " + ", ".join(sorted(unknown)))
    control_plane = manifest["control_plane"]
    return {
        "schema": "sam.embedded-modules.v1",
        "application": manifest["application"]["id"],
        "version": manifest["version"],
        "control_plane": {
            "repository": control_plane["repository"],
            "immutable_ref": validate_commit_ref(control_plane["immutable_ref"])
        },
        "modules": modules,
        "policy": {
            "default_enabled": False,
            "remote_execution": False,
            "secrets_in_repository": False,
            "activation_requires_review": True
        }
    }


def atomic_write(path: Path, content: str, overwrite: bool = False) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists() and not overwrite:
        raise FileExistsError(f"refusing to overwrite existing file: {path}")
    descriptor, temporary_name = tempfile.mkstemp(prefix=f".{path.name}.", dir=path.parent)
    temporary = Path(temporary_name)
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8", newline="\n") as stream:
            stream.write(content)
            stream.flush()
            os.fsync(stream.fileno())
        if path.exists() and not overwrite:
            raise FileExistsError(f"refusing to overwrite existing file: {path}")
        os.replace(temporary, path)
    finally:
        try:
            temporary.unlink(missing_ok=True)
        except OSError:
            pass


def install(
    repository_path: Path,
    selected_modules: set[str] | None = None,
    overwrite: bool = False,
    commit_ref: str | None = None
) -> list[Path]:
    target = repository_path.expanduser().resolve()
    if not target.is_dir() or not (target / ".git").exists():
        raise ValueError(f"target must be an existing Git working tree: {target}")

    manifest = load_manifest()
    control_plane = manifest["control_plane"]
    ref = validate_commit_ref(commit_ref or control_plane["immutable_ref"])
    modules = set(DEFAULT_MODULES if selected_modules is None else selected_modules)

    workflow = render_workflow(control_plane["repository"], ref)
    registry = build_module_registry(manifest, modules)
    outputs = {
        target / WORKFLOW_PATH: workflow,
        target / MODULES_PATH: json.dumps(registry, ensure_ascii=False, indent=2) + "\n"
    }

    collisions = [path for path in outputs if path.exists()]
    if collisions and not overwrite:
        names = ", ".join(str(path.relative_to(target)) for path in collisions)
        raise FileExistsError("existing SAM files were left untouched: " + names)

    written = []
    for path, output_content in outputs.items():
        atomic_write(path, output_content, overwrite=overwrite)
        written.append(path)
    return written


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Install SAM's pinned GitHub workflow and MEMENTO / Ynifed module registrations."
    )
    parser.add_argument("--repo", required=True, help="path to an existing target Git checkout")
    parser.add_argument(
        "--modules",
        nargs="*",
        choices=DEFAULT_MODULES,
        default=list(DEFAULT_MODULES),
        help="module registrations to include (default: memento ynifed)"
    )
    parser.add_argument(
        "--ref",
        help="full immutable SAM commit SHA; defaults to the manifest's reviewed ref"
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="replace the two SAM-owned files when they already exist"
    )
    args = parser.parse_args(argv)

    try:
        paths = install(
            Path(args.repo),
            set(args.modules),
            overwrite=args.force,
            commit_ref=args.ref
        )
    except (ValueError, FileExistsError, OSError) as exc:
        print(f"SAM install failed: {exc}", file=sys.stderr)
        return 2

    print("SAM integration installed:")
    for path in paths:
        print(f"  {path}")
    print("No secrets were added and no live GitHub write permission was granted.")
    print("Review and commit the generated workflow and .sam/modules.v1.json.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
