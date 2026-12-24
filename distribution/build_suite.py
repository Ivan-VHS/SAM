#!/usr/bin/env python3
"""Build a portable SAM Suite source and application bundle."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import zipfile
from datetime import datetime, timezone
from pathlib import Path

VERSION = "0.1.0"
SKIP_DIRS = {".git", ".venv", "venv", "node_modules", "__pycache__", ".pytest_cache", ".mypy_cache", "dist", "build"}
MEMENTO_FILES = (
    "index.html", "styles.css", "styles-part-2.css", "styles-part-3.css",
    "styles-part-4.css", "app.js", "policy.js", "policy.rpr",
    "policy-vectors.v1.json", "sw.js", "manifest.webmanifest", "version.json",
    "application.contract.json",
)


def git_revision(root: Path) -> str | None:
    try:
        result = subprocess.run(
            ["git", "rev-parse", "HEAD"], cwd=root, text=True,
            capture_output=True, check=False,
        )
        return result.stdout.strip() if result.returncode == 0 else None
    except OSError:
        return None


def copy_tree(source: Path, target: Path) -> None:
    if not source.is_dir():
        raise FileNotFoundError(f"Required directory not found: {source}")

    def ignore(_directory: str, names: list[str]) -> set[str]:
        return {
            name for name in names
            if name in SKIP_DIRS or name.endswith((".pyc", ".pyo", ".swp")) or name == ".DS_Store"
        }

    shutil.copytree(source, target, ignore=ignore)


def copy_file(source: Path, target: Path) -> None:
    if not source.is_file():
        raise FileNotFoundError(f"Required file not found: {source}")
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(source, target)


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def make_readme(root: Path, manifest: dict) -> None:
    ynifed = (
        "The independent Ynifed checkout is included in the Ynifed directory."
        if manifest["ynifed_source_included"]
        else "Only the Reaper-owned Ynifed integration contracts are included. The independent Ynifed application/runtime was not available to this build."
    )
    text = f"""# SAM Suite {manifest['version']}

Portable distribution of SAM, MEMENTO and the available Ynifed integration.

## Components

- **SAM** — Safe Auto-Merge control plane and GitHub repository-fleet CLI.
- **MEMENTO** — local-first installable PWA for living stickers, tasks and context.
- **Ynifed** — {ynifed}

The products retain separate ownership and data boundaries. This is a portable
source/application bundle, not a single native executable.

## Start

Python 3.10 or newer is required.

~~~sh
python suite.py doctor
python suite.py sam --version
python suite.py memento
python suite.py ynifed
~~~

On Windows, run run-suite.ps1. On macOS/Linux, run ./run-suite.sh.

### SAM

SAM commands are forwarded to the included CLI.

~~~sh
python suite.py sam --help
python suite.py sam fleet list
python suite.py sam fleet dry-run
~~~

Live auto-merge requests still require GitHub CLI authentication, gh, jq,
an allow-listed repository and explicit confirmation. SAM only requests
GitHub auto-merge; GitHub enforces the final merge requirements. No credentials
are embedded in this package.

Install the optional YAML validator:

~~~sh
python -m pip install -r requirements.txt
~~~

### MEMENTO

Run python suite.py memento. Open http://127.0.0.1:4173 and use the browser's
Install app command. Data stays in the current browser profile's local storage.
The application does not provide cloud sync, app-level encryption, or guaranteed
notifications while the browser is fully closed. Use JSON export/import to move
a workspace.

### Ynifed

Run python suite.py ynifed to validate the available Reaper contracts.
{ynifed}

This contract check is not a replacement for the independent Ynifed decision
archive, YNI/YNQ language tools or proof engine.

## Embed into other GitHub repositories

A consumer repository can call the reusable workflow:

~~~yaml
name: Build SAM Suite
on:
  workflow_dispatch:
  pull_request:
permissions:
  contents: read
jobs:
  bundle:
    uses: Ivan-VHS/SAM/.github/workflows/reusable-suite-bundle.yml@main
    with:
      sam-ref: main
      include-ynifed-source: false
~~~

To package a separately accessible Ynifed repository, set
include-ynifed-source to true and provide a repository-scoped token through
the ynifed-token secret.

## Provenance

bundle-info.json records the source revisions, MEMENTO release identity and
the Ynifed inclusion status. License files are retained with their sources.
"""
    (root / "README.md").write_text(text, encoding="utf-8")


def build(args: argparse.Namespace) -> Path:
    sam = args.sam_dir.resolve()
    reaper = args.reaper_dir.resolve()
    output = args.output.resolve()
    memento_source = reaper / "applications" / "memento"
    required_dirs = (sam, memento_source, memento_source / "assets", reaper / "reaper")
    for directory in required_dirs:
        if not directory.is_dir():
            raise FileNotFoundError(f"Required source directory not found: {directory}")
    for relative in MEMENTO_FILES:
        if not (memento_source / relative).is_file():
            raise FileNotFoundError(f"MEMENTO input missing: {relative}")

    design_css = reaper / "design-system" / "ivhs-concept-2027.css"
    copy_file(design_css, output / ".suite-design-css-check")
    (output / ".suite-design-css-check").unlink()

    output.mkdir(parents=True, exist_ok=True)
    name = f"SAM-Suite-{args.version}"
    package = output / name
    if package.exists():
        shutil.rmtree(package)
    package.mkdir(parents=True)

    copy_tree(sam, package / "SAM")

    memento = package / "MEMENTO"
    memento.mkdir()
    for relative in MEMENTO_FILES:
        copy_file(memento_source / relative, memento / relative)
    copy_tree(memento_source / "assets", memento / "assets")
    copy_file(reaper / "LICENSE", memento / "LICENSE")
    copy_file(design_css, memento / "design-system" / design_css.name)

    index = memento / "index.html"
    html = index.read_text(encoding="utf-8")
    html = html.replace("../../design-system/ivhs-concept-2027.css", "./design-system/ivhs-concept-2027.css")
    index.write_text(html, encoding="utf-8")

    worker = memento / "sw.js"
    sw = worker.read_text(encoding="utf-8")
    app_shell = "const APP_SHELL = ["
    if app_shell in sw and "./design-system/ivhs-concept-2027.css" not in sw:
        sw = sw.replace(app_shell, app_shell + '"./design-system/ivhs-concept-2027.css", ', 1)
    worker.write_text(sw, encoding="utf-8")

    (memento / "README.md").write_text(
        "# MEMENTO in SAM Suite\n\n"
        "This is the installable MEMENTO PWA assembled from the Reaper source tree.\n\n"
        "Run python suite.py memento from the bundle root. The app keeps data in "
        "the current browser profile's local storage. It does not provide cloud "
        "sync, app-level encryption or guaranteed notification delivery while "
        "the browser is fully closed. Use the application's JSON export/import "
        "to move a workspace.\n",
        encoding="utf-8",
    )

    runtime = package / "ReaperRuntime"
    copy_tree(reaper / "reaper", runtime / "reaper")
    copy_file(reaper / "pyproject.toml", runtime / "pyproject.toml")
    copy_file(reaper / "LICENSE", runtime / "LICENSE")

    contract_files = {
        "ecosystem/memento.rpr": "Contracts/MEMENTO/memento.rpr",
        "ecosystem/memento/rift.rpr": "Contracts/MEMENTO/rift.rpr",
        "ecosystem/ynifed.rpr": "Contracts/Ynifed/ynifed.rpr",
        "ecosystem/ynifed/repository.rpr": "Contracts/Ynifed/repository.rpr",
    }
    for source, destination in contract_files.items():
        copy_file(reaper / source, package / destination)

    full_ynifed = False
    if args.ynifed_dir:
        ynifed_source = args.ynifed_dir.resolve()
        if not ynifed_source.is_dir():
            raise FileNotFoundError(f"Ynifed source directory not found: {ynifed_source}")
        copy_tree(ynifed_source, package / "Ynifed")
        full_ynifed = True
    else:
        ynifed_dir = package / "Ynifed"
        ynifed_dir.mkdir()
        (ynifed_dir / "STATUS.md").write_text(
            "# Ynifed source status\n\n"
            "Only the Reaper-owned integration contracts in Contracts/Ynifed are included. "
            "The independent Ynifed source tree was not available during this build. "
            "No Ynifed application/runtime is claimed.\n",
            encoding="utf-8",
        )

    memento_version = json.loads((memento / "version.json").read_text(encoding="utf-8"))
    manifest = {
        "schema": "ivan-vhs.sam-suite-bundle.v1",
        "version": args.version,
        "built_at_utc": datetime.now(timezone.utc).isoformat(),
        "sam": {"repository": "https://github.com/Ivan-VHS/SAM", "revision": git_revision(sam)},
        "memento": {
            "source_repository": "https://github.com/Ivan-VHS/Reaper",
            "source_path": "applications/memento",
            "reaper_revision": git_revision(reaper),
            "release": memento_version.get("release"),
            "distribution": "installable PWA",
        },
        "ynifed": {
            "adapter_path": "Contracts/Ynifed/",
            "source_status": "full-source-included" if full_ynifed else "contract-adapter-only",
        },
        "ynifed_source_included": full_ynifed,
    }
    (package / "bundle-info.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    copy_file(Path(__file__).with_name("suite.py"), package / "suite.py")
    (package / "requirements.txt").write_text("PyYAML==6.0.2\n", encoding="utf-8")
    (package / "run-suite.sh").write_text(
        '#!/usr/bin/env sh\nset -eu\ncd "$(dirname "$0")"\nexec python3 suite.py "$@"\n',
        encoding="utf-8",
    )
    os.chmod(package / "run-suite.sh", 0o755)
    (package / "run-suite.ps1").write_text(
        "$ErrorActionPreference = 'Stop'\nSet-Location $PSScriptRoot\npy -3 suite.py @args\nexit $LASTEXITCODE\n",
        encoding="utf-8",
    )
    make_readme(package, manifest)

    archive = output / f"{name}.zip"
    if archive.exists():
        archive.unlink()
    with zipfile.ZipFile(archive, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as zipped:
        for path in sorted(package.rglob("*")):
            if path.is_file():
                zipped.write(path, Path(name) / path.relative_to(package))

    digest = sha256(archive)
    print(f"SAM_SUITE_BUNDLE:PASS {args.version}")
    print(f"SAM_SUITE_ZIP:{archive}")
    print(f"SAM_SUITE_SHA256:{digest}")
    print(f"YNIFED_SOURCE:{'included' if full_ynifed else 'adapter-only'}")
    return archive


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sam-dir", type=Path, required=True)
    parser.add_argument("--reaper-dir", type=Path, required=True)
    parser.add_argument("--ynifed-dir", type=Path)
    parser.add_argument("--output", type=Path, default=Path("dist"))
    parser.add_argument("--version", default=VERSION)
    args = parser.parse_args()
    try:
        build(args)
    except (OSError, RuntimeError, ValueError, json.JSONDecodeError) as error:
        print(f"SAM_SUITE_BUNDLE:FAIL {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
