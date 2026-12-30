"""Shared repository and process helpers for SAM Workbench.

The package intentionally has no third-party runtime dependencies. All Git
commands are invoked with argument arrays, bounded timeouts and no shell.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
from pathlib import Path, PurePosixPath
from typing import Any, Iterable

MAX_TEXT_BYTES = 2 * 1024 * 1024
SKIP_PARTS = {
    ".git", ".venv", "venv", "node_modules", "vendor", "dist", "build",
    "target", "bin", "obj", "__pycache__", ".next", ".cache",
}
SENSITIVE_NAMES = {
    ".env", ".env.local", ".env.production", "id_rsa", "id_ed25519",
    "credentials", "secrets.json", "service-account.json",
}


class WorkbenchError(RuntimeError):
    """An expected, user-correctable Workbench failure."""


def run_command(
    command: list[str],
    *,
    cwd: Path | None = None,
    timeout: int = 30,
    input_text: str | None = None,
) -> subprocess.CompletedProcess[str]:
    if not command or not all(isinstance(part, str) for part in command):
        raise WorkbenchError("command must be a non-empty string argument list")
    try:
        return subprocess.run(
            command,
            cwd=str(cwd) if cwd else None,
            input=input_text,
            text=True,
            encoding="utf-8",
            errors="replace",
            capture_output=True,
            timeout=timeout,
            check=False,
            shell=False,
        )
    except FileNotFoundError as exc:
        raise WorkbenchError(f"required executable not found: {command[0]}") from exc
    except subprocess.TimeoutExpired as exc:
        raise WorkbenchError(f"command timed out after {timeout}s: {command[0]}") from exc
    except OSError as exc:
        raise WorkbenchError(f"cannot run {command[0]}: {exc}") from exc


def git(repo: Path, *args: str, timeout: int = 30, check: bool = True) -> str:
    root = repo.resolve()
    if shutil.which("git") is None:
        raise WorkbenchError("Git is required for repository operations")
    result = run_command(["git", "-C", str(root), *args], timeout=timeout)
    if check and result.returncode != 0:
        detail = result.stderr.strip() or result.stdout.strip() or "unknown Git error"
        raise WorkbenchError(f"git {' '.join(args[:3])} failed: {detail}")
    return result.stdout


def repo_root(repo: str | Path) -> Path:
    candidate = Path(repo).expanduser().resolve()
    if not candidate.exists() or not candidate.is_dir():
        raise WorkbenchError(f"repository directory does not exist: {candidate}")
    root_text = git(candidate, "rev-parse", "--show-toplevel").strip()
    if not root_text:
        raise WorkbenchError(f"not a Git working tree: {candidate}")
    return Path(root_text).resolve()


def tracked_paths(repo: Path, include_untracked: bool = False) -> list[str]:
    raw = git(repo, "ls-files", "-z")
    paths = {item for item in raw.split("\0") if item}
    if include_untracked:
        extra = git(repo, "ls-files", "--others", "--exclude-standard", "-z")
        paths.update(item for item in extra.split("\0") if item)
    return sorted(paths)


def should_skip_path(relative: str) -> bool:
    path = PurePosixPath(relative)
    return any(part in SKIP_PARTS for part in path.parts)


def is_sensitive_path(relative: str) -> bool:
    path = PurePosixPath(relative)
    name = path.name.lower()
    if name in SENSITIVE_NAMES or name.startswith(".env."):
        return True
    if name.endswith((".pem", ".key", ".p12", ".pfx")):
        return True
    if "secret" in name or "credential" in name:
        return True
    return False


def resolve_repo_file(repo: Path, relative: str, *, must_exist: bool = True) -> Path:
    if not relative or "\0" in relative:
        raise WorkbenchError("file path must be a non-empty repository-relative path")
    supplied = PurePosixPath(relative.replace("\\", "/"))
    if supplied.is_absolute() or any(part == ".." for part in supplied.parts):
        raise WorkbenchError("path traversal is not allowed")
    candidate = (repo / Path(*supplied.parts)).resolve(strict=must_exist)
    root = repo.resolve()
    if candidate != root and root not in candidate.parents:
        raise WorkbenchError("resolved file path escapes the repository")
    if must_exist and not candidate.is_file():
        raise WorkbenchError(f"not a regular file: {relative}")
    return candidate


def read_text(path: Path, *, max_bytes: int = MAX_TEXT_BYTES) -> str:
    try:
        size = path.stat().st_size
        if size > max_bytes:
            raise WorkbenchError(f"file exceeds the {max_bytes}-byte read limit: {path.name}")
        data = path.read_bytes()
    except OSError as exc:
        raise WorkbenchError(f"cannot read {path}: {exc}") from exc
    if b"\0" in data[:8192]:
        raise WorkbenchError(f"binary file is not supported: {path.name}")
    return data.decode("utf-8", errors="replace")


def load_json(path: Path) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except OSError as exc:
        raise WorkbenchError(f"cannot read JSON file {path}: {exc}") from exc
    except json.JSONDecodeError as exc:
        raise WorkbenchError(
            f"invalid JSON in {path}:{exc.lineno}:{exc.colno}: {exc.msg}"
        ) from exc


def git_status(repo: Path) -> dict[str, Any]:
    status = git(repo, "status", "--porcelain=v1", "--untracked-files=normal")
    branch = git(repo, "branch", "--show-current").strip() or "detached"
    revision = git(repo, "rev-parse", "HEAD").strip()
    return {
        "branch": branch,
        "revision": revision,
        "dirty": bool(status.strip()),
        "status_entries": sum(1 for line in status.splitlines() if line.strip()),
    }


def unique_strings(values: Iterable[str]) -> list[str]:
    return sorted({value for value in values if value})


def json_text(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True)
