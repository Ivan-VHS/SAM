"""Safe local-clone file manager for GitHub-backed repositories.

The Git clone is the source of truth. Listing, search and preview are read-only;
sensitive paths are hidden unless explicitly requested, and preview text is
redacted by default.
"""

from __future__ import annotations

import fnmatch
from pathlib import Path
from typing import Any

from .common import (
    WorkbenchError, is_sensitive_path, read_text, repo_root,
    resolve_repo_file, should_skip_path, tracked_paths,
)
from .security_radar import redact_text


def list_files(
    repo: str | Path,
    *,
    prefix: str = "",
    limit: int = 200,
    include_sensitive: bool = False,
) -> dict[str, Any]:
    root = repo_root(repo)
    if limit < 1 or limit > 500:
        raise WorkbenchError("file listing limit must be between 1 and 500")
    normalized = prefix.replace("\\", "/").strip("/")
    rows: list[dict[str, Any]] = []
    for relative in tracked_paths(root):
        if normalized and not (relative == normalized or relative.startswith(normalized + "/")):
            continue
        if should_skip_path(relative):
            continue
        sensitive = is_sensitive_path(relative)
        if sensitive and not include_sensitive:
            continue
        try:
            safe_path = resolve_repo_file(root, relative)
            size = safe_path.stat().st_size
        except (OSError, WorkbenchError):
            continue
        rows.append({"path": relative, "bytes": size, "sensitive": sensitive})
        if len(rows) >= limit:
            break
    return {
        "schema": "sam.workbench.github-file-manager.v1",
        "repository": str(root),
        "operation": "list",
        "count": len(rows),
        "limit": limit,
        "files": rows,
        "read_only": True,
    }


def search_files(
    repo: str | Path,
    query: str,
    *,
    glob: str = "*",
    limit: int = 100,
    include_sensitive: bool = False,
) -> dict[str, Any]:
    root = repo_root(repo)
    if not query:
        raise WorkbenchError("search query must not be empty")
    if limit < 1 or limit > 500:
        raise WorkbenchError("search result limit must be between 1 and 500")
    matches: list[dict[str, Any]] = []
    folded = query.casefold()
    for relative in tracked_paths(root):
        if should_skip_path(relative) or not fnmatch.fnmatch(relative, glob):
            continue
        sensitive = is_sensitive_path(relative)
        if sensitive and not include_sensitive:
            continue
        try:
            safe_path = resolve_repo_file(root, relative)
            text = read_text(safe_path, max_bytes=512 * 1024)
        except WorkbenchError:
            continue
        for line_number, line in enumerate(text.splitlines(), start=1):
            if folded in line.casefold():
                matches.append({
                    "path": relative,
                    "line": line_number,
                    "text": line if include_sensitive else redact_text(line),
                })
                if len(matches) >= limit:
                    break
        if len(matches) >= limit:
            break
    return {
        "schema": "sam.workbench.github-file-manager.v1",
        "repository": str(root),
        "operation": "search",
        "query": query,
        "count": len(matches),
        "matches": matches,
        "read_only": True,
    }


def show_file(
    repo: str | Path,
    relative: str,
    *,
    allow_sensitive: bool = False,
    raw: bool = False,
    max_bytes: int = 256 * 1024,
) -> dict[str, Any]:
    root = repo_root(repo)
    sensitive = is_sensitive_path(relative)
    if sensitive and not allow_sensitive:
        raise WorkbenchError("sensitive file preview denied; pass --include-sensitive explicitly")
    path = resolve_repo_file(root, relative)
    text = read_text(path, max_bytes=max_bytes)
    display = text if raw else redact_text(text)
    return {
        "schema": "sam.workbench.github-file-manager.v1",
        "repository": str(root),
        "operation": "show",
        "path": relative,
        "bytes": path.stat().st_size,
        "sensitive": sensitive,
        "redacted": not raw,
        "content": display,
        "read_only": True,
    }
