"""Pinned Reaper reference-runtime bootstrap and conformance runner for SAM."""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
import venv
from pathlib import Path

PIN = "577bc5d8b55b4a1ca93b3d509ded20205d976ce3"
REPOSITORY = "Ivan-VHS/Reaper"
RUNTIME_DIR = Path(".sam-runtime/reaper")
ARCHIVE_URL = f"https://github.com/{REPOSITORY}/archive/{PIN}.tar.gz"
SMOKE_CASES = (
    ("reaper_ecosystem/domain_contract_smoke_v1.rpr", "SAM_REAPER_ECOSYSTEM_CONTRACT_V1:PASS"),
    ("reaper_ecosystem/maintenance_admin_smoke_v1.rpr", "SAM_MAINTENANCE_ADMIN_V1:PASS"),
)


def _safe_runtime_directory(root: Path) -> Path:
    base = root.resolve()
    parent = base / ".sam-runtime"
    target = base / RUNTIME_DIR
    if parent.is_symlink() or target.is_symlink():
        raise ValueError("SAM runtime path cannot contain symlinks")
    resolved = target.resolve()
    try:
        resolved.relative_to(base)
    except ValueError as exc:
        raise ValueError("SAM runtime path escapes the repository") from exc
    return target


def _python_in_venv(root: Path) -> Path:
    directory = _safe_runtime_directory(root)
    candidates = (
        directory / "Scripts" / "python.exe",
        directory / "bin" / "python",
        directory / "bin" / "python3",
    )
    return next((path for path in candidates if path.is_file()), candidates[0])


def runtime_python(root: Path) -> Path | None:
    local = _python_in_venv(root)
    if local.is_file():
        return local
    host_python = os.environ.get("SAM_REAPER_PYTHON")
    if host_python:
        candidate = Path(host_python).expanduser().resolve()
        return candidate if candidate.is_file() else None
    return None


def install(root: Path) -> int:
    try:
        environment = _safe_runtime_directory(root)
        python_path = _python_in_venv(root)
    except ValueError as exc:
        print(f"Refusing to install Reaper runtime: {exc}", file=sys.stderr)
        return 2
    if not python_path.is_file():
        venv.EnvBuilder(with_pip=True, clear=False).create(environment)
        python_path = _python_in_venv(root)
    if not python_path.is_file():
        print("ERROR: isolated Reaper environment did not produce a Python executable", file=sys.stderr)
        return 2
    print(f"Installing {REPOSITORY}@{PIN[:12]} into {environment}")
    result = subprocess.run(
        [str(python_path), "-m", "pip", "install", "--no-deps", ARCHIVE_URL],
        cwd=root,
        check=False,
    )
    if result.returncode == 0:
        print("Reaper runtime installed in the SAM-managed isolated environment.")
    return result.returncode


def verify(root: Path) -> int:
    try:
        python_path = runtime_python(root)
    except ValueError as exc:
        print(f"ERROR: unsafe Reaper runtime path: {exc}", file=sys.stderr)
        return 2
    if python_path is None:
        print("Reaper runtime is not installed. Run: python tools/samctl.py language install", file=sys.stderr)
        return 2
    version = subprocess.run(
        [str(python_path), "-m", "reaper", "--version"],
        cwd=root,
        capture_output=True,
        text=True,
        check=False,
    )
    if version.returncode != 0:
        print(version.stderr.strip() or "Reaper runtime version check failed", file=sys.stderr)
        return version.returncode
    print(version.stdout.strip() or version.stderr.strip() or "Reaper runtime available")
    for relative, expected_marker in SMOKE_CASES:
        source = root / relative
        if not source.is_file():
            print(f"ERROR: missing Reaper conformance source: {relative}", file=sys.stderr)
            return 2
        checked = subprocess.run(
            [str(python_path), "-m", "reaper", "--check", relative],
            cwd=root, capture_output=True, text=True, check=False,
        )
        if checked.returncode != 0:
            print(checked.stdout.strip(), file=sys.stderr)
            print(checked.stderr.strip(), file=sys.stderr)
            return checked.returncode
        executed = subprocess.run(
            [str(python_path), "-m", "reaper", relative],
            cwd=root, capture_output=True, text=True, check=False,
        )
        if executed.returncode != 0 or expected_marker not in executed.stdout:
            print(f"ERROR: Reaper conformance failed: {relative}", file=sys.stderr)
            print(executed.stdout.strip(), file=sys.stderr)
            print(executed.stderr.strip(), file=sys.stderr)
            return executed.returncode or 1
        print(f"PASS {relative}")
    return 0


def uninstall(root: Path, confirmation: str | None) -> int:
    if confirmation != "REMOVE-REAPER":
        print("Refusing to remove the isolated runtime; pass --confirm REMOVE-REAPER.", file=sys.stderr)
        return 2
    try:
        environment = _safe_runtime_directory(root)
    except ValueError as exc:
        print(f"Refusing to remove Reaper runtime: {exc}", file=sys.stderr)
        return 2
    if environment.exists():
        shutil.rmtree(environment)
        print("Removed only the SAM-managed isolated Reaper runtime.")
    else:
        print("The SAM-managed Reaper runtime is already absent.")
    return 0
