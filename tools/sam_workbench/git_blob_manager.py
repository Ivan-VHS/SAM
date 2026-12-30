"""Binary-safe operations on immutable Git blob objects in a local clone.

Blob objects contain bytes only. Paths and executable bits belong to Git tree
entries, not blobs. This module never changes a branch, index, commit or remote.
"""

from __future__ import annotations

import filecmp
import os
import re
import subprocess
import tempfile
from pathlib import Path, PurePosixPath
from typing import Any

from .common import WorkbenchError, is_sensitive_path, repo_root, should_skip_path

SCHEMA = "sam.workbench.git-blob.v1"
MAX_LIST_LIMIT = 500
_OID_RE = re.compile(r"^[0-9a-f]+$")


def _git(repo: Path, *args: str, timeout: int = 30) -> str:
    try:
        result = subprocess.run(
            ["git", "-C", str(repo), *args],
            check=False,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout,
            shell=False,
        )
    except FileNotFoundError as exc:
        raise WorkbenchError("Git is required for blob operations") from exc
    except subprocess.TimeoutExpired as exc:
        raise WorkbenchError(f"Git blob operation timed out after {timeout}s") from exc
    except OSError as exc:
        raise WorkbenchError(f"cannot run Git blob operation: {exc}") from exc
    if result.returncode:
        detail = result.stderr.strip() or result.stdout.strip() or "unknown Git error"
        raise WorkbenchError(f"git {' '.join(args[:3])} failed: {detail}")
    return result.stdout


def _object_format(repo: Path) -> tuple[str, int]:
    value = _git(repo, "rev-parse", "--show-object-format").strip()
    sizes = {"sha1": 40, "sha256": 64}
    if value not in sizes:
        raise WorkbenchError(f"unsupported Git object format: {value or 'unknown'}")
    return value, sizes[value]


def _validate_oid(repo: Path, oid: str) -> str:
    _, expected_length = _object_format(repo)
    normalized = oid.strip().lower()
    if len(normalized) != expected_length or not _OID_RE.fullmatch(normalized):
        raise WorkbenchError(
            f"blob ID must be a full {expected_length}-character hexadecimal object ID"
        )
    return normalized


def _require_blob(repo: Path, oid: str) -> dict[str, Any]:
    normalized = _validate_oid(repo, oid)
    kind = _git(repo, "cat-file", "-t", normalized).strip()
    if kind != "blob":
        raise WorkbenchError(f"Git object {normalized} is {kind or 'unknown'}, not a blob")
    size_text = _git(repo, "cat-file", "-s", normalized).strip()
    try:
        size = int(size_text)
    except ValueError as exc:
        raise WorkbenchError(f"Git returned an invalid blob size for {normalized}") from exc
    return {"sha": normalized, "type": "blob", "size_bytes": size}


def _source_file(file_path: str | Path, *, include_sensitive: bool) -> Path:
    supplied = Path(file_path).expanduser()
    if supplied.is_symlink():
        raise WorkbenchError("symbolic-link inputs are not accepted for blob operations")
    try:
        path = supplied.resolve(strict=True)
    except OSError as exc:
        raise WorkbenchError(f"cannot resolve input file: {exc}") from exc
    if not path.is_file():
        raise WorkbenchError("blob input must be an existing regular file")
    if is_sensitive_path(path.name) and not include_sensitive:
        raise WorkbenchError(
            "sensitive input file denied; pass --include-sensitive explicitly"
        )
    return path


def _destination(output_path: str | Path, *, overwrite: bool) -> Path:
    supplied = Path(output_path).expanduser()
    if supplied.name in {"", ".", ".."}:
        raise WorkbenchError("blob export destination must name a file")
    if supplied.is_symlink():
        raise WorkbenchError("symbolic-link export destinations are not accepted")
    target = supplied.absolute()
    try:
        target.parent.mkdir(parents=True, exist_ok=True)
    except OSError as exc:
        raise WorkbenchError(f"cannot create export directory: {exc}") from exc
    if target.exists() and target.is_dir():
        raise WorkbenchError("blob export destination is a directory")
    if target.exists() and not overwrite:
        raise WorkbenchError("export destination already exists; pass --force to replace it")
    return target


def _write_blob_to_path(repo: Path, oid: str, path: Path) -> None:
    try:
        with path.open("wb") as stream:
            result = subprocess.run(
                ["git", "-C", str(repo), "cat-file", "blob", oid],
                stdout=stream,
                stderr=subprocess.PIPE,
                check=False,
                timeout=300,
                shell=False,
            )
            stream.flush()
            os.fsync(stream.fileno())
    except FileNotFoundError as exc:
        raise WorkbenchError("Git is required for blob export") from exc
    except subprocess.TimeoutExpired as exc:
        raise WorkbenchError("Git blob export timed out after 300s") from exc
    except OSError as exc:
        raise WorkbenchError(f"cannot write blob export: {exc}") from exc
    if result.returncode:
        detail = result.stderr.decode("utf-8", errors="replace").strip()
        raise WorkbenchError(f"git cat-file failed: {detail or 'unknown Git error'}")

    actual = _git(repo, "hash-object", "--no-filters", "--", str(path), timeout=300).strip()
    if actual != oid:
        raise WorkbenchError("exported bytes failed Git object-ID verification")


def list_blobs(
    repo: str | Path,
    *,
    revision: str = "HEAD",
    prefix: str = "",
    limit: int = 200,
    include_sensitive: bool = False,
) -> dict[str, Any]:
    root = repo_root(repo)
    if limit < 1 or limit > MAX_LIST_LIMIT:
        raise WorkbenchError(f"blob listing limit must be between 1 and {MAX_LIST_LIMIT}")
    if not revision or len(revision) > 256 or "\0" in revision or revision.startswith("-"):
        raise WorkbenchError("revision must be a valid non-option Git revision")
    normalized_prefix = prefix.replace("\\", "/").strip("/")
    prefix_path = PurePosixPath(normalized_prefix)
    if prefix_path.is_absolute() or ".." in prefix_path.parts:
        raise WorkbenchError("blob path prefix must stay inside the repository tree")

    tree_sha = _git(
        root, "rev-parse", "--verify", "--end-of-options", f"{revision}^{{tree}}"
    ).strip()
    try:
        result = subprocess.run(
            ["git", "-C", str(root), "ls-tree", "-r", "-z", "-l", "--full-tree", tree_sha],
            check=False,
            capture_output=True,
            timeout=60,
            shell=False,
        )
    except (FileNotFoundError, OSError, subprocess.TimeoutExpired) as exc:
        raise WorkbenchError(f"cannot enumerate Git tree: {exc}") from exc
    if result.returncode:
        detail = result.stderr.decode("utf-8", errors="replace").strip()
        raise WorkbenchError(f"git ls-tree failed: {detail or 'unknown Git error'}")

    rows: list[dict[str, Any]] = []
    for record in result.stdout.split(b"\0"):
        if not record:
            continue
        metadata, separator, raw_path = record.partition(b"\t")
        if not separator:
            continue
        fields = metadata.decode("ascii", errors="strict").split()
        if len(fields) < 3 or fields[1] != "blob":
            continue
        mode, _, oid = fields[:3]
        relative = raw_path.decode("utf-8", errors="surrogateescape").replace("\\", "/")
        if normalized_prefix and not (
            relative == normalized_prefix or relative.startswith(normalized_prefix + "/")
        ):
            continue
        if should_skip_path(relative):
            continue
        sensitive = is_sensitive_path(relative)
        if sensitive and not include_sensitive:
            continue
        size = None
        if len(fields) >= 4 and fields[3] != "-":
            try:
                size = int(fields[3])
            except ValueError:
                size = None
        rows.append({"path": relative, "sha": oid, "mode": mode, "size_bytes": size, "sensitive": sensitive})
        if len(rows) >= limit:
            break

    return {
        "schema": SCHEMA,
        "repository": str(root),
        "operation": "list",
        "revision": revision,
        "tree_sha": tree_sha,
        "count": len(rows),
        "limit": limit,
        "blobs": rows,
        "remote_write": False,
    }


def inspect_blob(repo: str | Path, sha: str) -> dict[str, Any]:
    root = repo_root(repo)
    info = _require_blob(root, sha)
    return {
        "schema": SCHEMA,
        "repository": str(root),
        "operation": "info",
        **info,
        "content_model": "raw-bytes",
        "mutable": False,
        "remote_write": False,
    }


def create_blob(
    repo: str | Path,
    file_path: str | Path,
    *,
    include_sensitive: bool = False,
) -> dict[str, Any]:
    root = repo_root(repo)
    source = _source_file(file_path, include_sensitive=include_sensitive)
    sha = _git(
        root, "hash-object", "-w", "--no-filters", "--", str(source), timeout=300
    ).strip()
    info = _require_blob(root, sha)
    return {
        "schema": SCHEMA,
        "repository": str(root),
        "operation": "create",
        **info,
        "source_name": source.name,
        "stored_in": "local_git_object_database",
        "tree_references_created": 0,
        "commit_created": False,
        "remote_uploaded": False,
        "remote_write": False,
    }


def export_blob(
    repo: str | Path,
    sha: str,
    output_path: str | Path,
    *,
    overwrite: bool = False,
) -> dict[str, Any]:
    root = repo_root(repo)
    info = _require_blob(root, sha)
    target = _destination(output_path, overwrite=overwrite)
    descriptor, temporary_name = tempfile.mkstemp(prefix=".sam-blob-", dir=target.parent)
    os.close(descriptor)
    temporary = Path(temporary_name)
    try:
        _write_blob_to_path(root, info["sha"], temporary)
        actual_size = temporary.stat().st_size
        if actual_size != info["size_bytes"]:
            raise WorkbenchError("exported blob size does not match Git metadata")
        if overwrite:
            os.replace(temporary, target)
        else:
            try:
                # Same-directory hard-link publication is atomic and refuses to
                # replace an existing target. Fail closed if the filesystem does
                # not support it rather than exposing a partially copied file.
                os.link(temporary, target)
            except FileExistsError as exc:
                raise WorkbenchError("export destination already exists; pass --force to replace it") from exc
            except OSError as exc:
                raise WorkbenchError(f"cannot atomically publish blob export: {exc}") from exc
            temporary.unlink(missing_ok=True)
    except Exception:
        temporary.unlink(missing_ok=True)
        raise
    return {
        "schema": SCHEMA,
        "repository": str(root),
        "operation": "export",
        "sha": info["sha"],
        "size_bytes": info["size_bytes"],
        "output": str(target),
        "overwritten": overwrite,
        "bytes_verified": True,
        "remote_write": False,
    }


def verify_blob(
    repo: str | Path,
    sha: str,
    file_path: str | Path,
    *,
    include_sensitive: bool = False,
) -> dict[str, Any]:
    root = repo_root(repo)
    info = _require_blob(root, sha)
    source = _source_file(file_path, include_sensitive=include_sensitive)
    actual_sha = _git(
        root, "hash-object", "--no-filters", "--", str(source), timeout=300
    ).strip()
    actual_size = source.stat().st_size
    matches = actual_sha == info["sha"] and actual_size == info["size_bytes"]
    return {
        "schema": SCHEMA,
        "repository": str(root),
        "operation": "verify",
        "expected_sha": info["sha"],
        "actual_sha": actual_sha,
        "expected_size_bytes": info["size_bytes"],
        "actual_size_bytes": actual_size,
        "matches": matches,
        "remote_write": False,
    }


def compare_blobs(repo: str | Path, left_sha: str, right_sha: str) -> dict[str, Any]:
    root = repo_root(repo)
    left = _require_blob(root, left_sha)
    right = _require_blob(root, right_sha)
    if left["sha"] == right["sha"]:
        same = True
    elif left["size_bytes"] != right["size_bytes"]:
        same = False
    else:
        with tempfile.TemporaryDirectory(prefix="sam-blob-compare-") as directory:
            left_path = Path(directory) / "left.bin"
            right_path = Path(directory) / "right.bin"
            _write_blob_to_path(root, left["sha"], left_path)
            _write_blob_to_path(root, right["sha"], right_path)
            same = filecmp.cmp(left_path, right_path, shallow=False)
    return {
        "schema": SCHEMA,
        "repository": str(root),
        "operation": "compare",
        "left": left,
        "right": right,
        "same_content": same,
        "remote_write": False,
    }
