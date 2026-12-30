"""Read-only secret and unsafe-pattern scan.

Findings contain location and rule identifiers only. Matched values and source
lines are never returned or written to reports.
"""

from __future__ import annotations

import hashlib
import re
from pathlib import Path
from typing import Any

from .common import WorkbenchError, repo_root, tracked_paths, should_skip_path, read_text

SECRET_PATTERNS = (
    ("private-key", re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----")),
    ("github-classic-token", re.compile(r"\bgh[pousr]_[A-Za-z0-9_]{20,}\b")),
    ("github-fine-grained-token", re.compile(r"\bgithub_pat_[A-Za-z0-9_]{20,}\b")),
    ("aws-access-key", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("slack-token", re.compile(r"\bxox[baprs]-[A-Za-z0-9-]{20,}\b")),
    ("generic-secret-assignment", re.compile(
        r"""(?i)\b(?:api[_-]?key|access[_-]?token|client[_-]?secret|password|passwd|secret)\b\s*[:=]\s*["']?([^\s"'#,;]{12,})"""
    )),
)
PLACEHOLDERS = {
    "changeme", "change_me", "replace_me", "placeholder", "your_token",
    "your_api_key", "example", "dummy", "redacted", "none", "null",
}
UNSAFE_PATTERNS = (
    ("shell-pipe-execution", "high", re.compile(r"(?i)\b(?:curl|wget)\b[^\n|]*\|\s*(?:sh|bash)\b")),
    ("dynamic-eval", "medium", re.compile(r"\beval\s*\(")),
    ("shell-true", "medium", re.compile(r"\bshell\s*=\s*True\b")),
    ("workflow-write-all", "high", re.compile(r"(?im)^\s*permissions\s*:\s*write-all\s*$")),
    ("pull-request-target", "medium", re.compile(r"(?im)^\s*pull_request_target\s*:")),
)


def _placeholder(value: str) -> bool:
    normalized = value.strip().strip("'\"").lower()
    if normalized in PLACEHOLDERS:
        return True
    return any(word in normalized for word in ("secrets.", "$secret", "process.env.", "os.environ"))


def _fingerprint(relative: str, line_number: int, code: str) -> str:
    raw = f"{relative}:{line_number}:{code}".encode("utf-8")
    return hashlib.sha256(raw).hexdigest()[:16]


def redact_text(text: str) -> str:
    """Return display-safe text with common credential formats masked."""
    result = text
    for code, pattern in SECRET_PATTERNS:
        if code == "generic-secret-assignment":
            def replace_assignment(match: re.Match[str]) -> str:
                prefix = match.group(0)[:match.start(1) - match.start()]
                return prefix + "[REDACTED]"
            result = pattern.sub(replace_assignment, result)
        else:
            result = pattern.sub("[REDACTED]", result)
    return result


def scan_repository(repo: str | Path, *, include_untracked: bool = False) -> dict[str, Any]:
    root = repo_root(repo)
    paths = [item for item in tracked_paths(root, include_untracked) if not should_skip_path(item)]
    findings: list[dict[str, Any]] = []
    warnings: list[dict[str, str]] = []
    scanned = 0
    for relative in paths:
        absolute = root / relative
        try:
            if absolute.is_symlink() or not absolute.is_file():
                continue
            text = read_text(absolute, max_bytes=2 * 1024 * 1024)
        except WorkbenchError as exc:
            warnings.append({"path": relative, "code": "file-not-scanned", "detail": str(exc)})
            continue
        except OSError as exc:
            warnings.append({"path": relative, "code": "file-not-scanned", "detail": str(exc)})
            continue
        scanned += 1
        for line_number, line in enumerate(text.splitlines(), start=1):
            for code, pattern in SECRET_PATTERNS:
                match = pattern.search(line)
                if not match:
                    continue
                if code == "generic-secret-assignment" and _placeholder(match.group(1)):
                    continue
                findings.append({
                    "id": _fingerprint(relative, line_number, code),
                    "path": relative,
                    "line": line_number,
                    "code": code,
                    "severity": "critical" if code == "private-key" else "high",
                    "category": "secret",
                    "value": "[REDACTED]",
                })
                break
            for code, severity, pattern in UNSAFE_PATTERNS:
                if pattern.search(line):
                    findings.append({
                        "id": _fingerprint(relative, line_number, code),
                        "path": relative,
                        "line": line_number,
                        "code": code,
                        "severity": severity,
                        "category": "unsafe-pattern",
                    })
    unique = {(item["path"], item["line"], item["code"]): item for item in findings}
    ordered = sorted(unique.values(), key=lambda item: (item["path"], item["line"], item["code"]))
    counts: dict[str, int] = {}
    for item in ordered:
        counts[item["severity"]] = counts.get(item["severity"], 0) + 1
    return {
        "schema": "sam.workbench.security-radar.v1",
        "repository": str(root),
        "files_considered": len(paths),
        "files_scanned": scanned,
        "finding_count": len(ordered),
        "severity_counts": counts,
        "findings": ordered,
        "warnings": warnings,
        "secret_values_disclosed": False,
        "execution_boundary": "static read-only scan; no quarantine, deletion, process inspection or automatic blocking",
    }
