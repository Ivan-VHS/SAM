"""Pull-request risk intelligence using the authenticated GitHub CLI.

This module only reads PR metadata and diffs. It never comments, edits, queues
or merges a pull request.
"""

from __future__ import annotations

import json
import shutil
from pathlib import Path
from typing import Any

from .common import WorkbenchError, run_command, repo_root

JSON_FIELDS = (
    "number,title,state,isDraft,baseRefName,headRefName,headRefOid,"
    "baseRefOid,labels,reviews,statusCheckRollup,files,url"
)

HIGH_RISK_PATH_PARTS = (
    "auth", "security", "secret", "crypto", "migration", "migrations",
    ".github/workflows", "permissions", "identity", "payment",
)
MEDIUM_RISK_PATH_PARTS = (
    "infra", "deploy", "database", "schema", "lock", "dependency",
    "workflow", "config", "policy",
)
SUCCESS_STATES = {"SUCCESS", "SUCCESSFUL", "COMPLETED"}
FAIL_STATES = {"FAILURE", "FAILED", "ERROR", "TIMED_OUT", "CANCELLED"}


def classify_pr_risk(files: list[dict[str, Any]], additions: int, deletions: int) -> dict[str, Any]:
    score = 0
    signals: list[dict[str, str]] = []
    paths = [str(item.get("path") or item.get("name") or "") for item in files]

    high = [path for path in paths if any(token in path.lower() for token in HIGH_RISK_PATH_PARTS)]
    medium = [path for path in paths if any(token in path.lower() for token in MEDIUM_RISK_PATH_PARTS)]
    if high:
        score += min(35, 15 + 4 * len(high))
        signals.append({"level": "high", "code": "sensitive-surface", "detail": f"{len(high)} sensitive path(s) changed"})
    if medium:
        score += min(18, 5 + 2 * len(medium))
        signals.append({"level": "medium", "code": "platform-surface", "detail": f"{len(medium)} platform/config path(s) changed"})
    if len(paths) >= 20:
        score += 18
        signals.append({"level": "high", "code": "wide-change", "detail": f"{len(paths)} files changed"})
    elif len(paths) >= 8:
        score += 9
        signals.append({"level": "medium", "code": "multi-file-change", "detail": f"{len(paths)} files changed"})
    total_lines = max(0, additions) + max(0, deletions)
    if total_lines >= 1000:
        score += 18
        signals.append({"level": "high", "code": "large-diff", "detail": f"{total_lines} changed lines"})
    elif total_lines >= 300:
        score += 9
        signals.append({"level": "medium", "code": "non-trivial-diff", "detail": f"{total_lines} changed lines"})
    score = min(100, score)
    level = "critical" if score >= 80 else "high" if score >= 55 else "medium" if score >= 25 else "low"
    return {
        "score": score,
        "level": level,
        "signals": signals,
        "changed_files": len(paths),
        "additions": max(0, additions),
        "deletions": max(0, deletions),
    }


def _distinct_approvals(reviews: list[dict[str, Any]]) -> int:
    latest: dict[str, str] = {}
    for review in reviews:
        user = review.get("author") or review.get("user") or {}
        login = user.get("login") if isinstance(user, dict) else None
        state = str(review.get("state") or "").upper()
        if login:
            latest[str(login)] = state
    return sum(1 for state in latest.values() if state == "APPROVED")


def _check_summary(checks: list[Any]) -> dict[str, Any]:
    if not checks:
        return {"present": False, "state": "unknown", "total": 0, "failed": 0, "pending": 0}
    failed = 0
    pending = 0
    for item in checks:
        if not isinstance(item, dict):
            pending += 1
            continue
        conclusion = str(item.get("conclusion") or item.get("state") or "").upper()
        status = str(item.get("status") or "").upper()
        if conclusion in FAIL_STATES:
            failed += 1
        elif conclusion in SUCCESS_STATES:
            continue
        elif status in {"COMPLETED"} and conclusion in {"NEUTRAL", "SKIPPED", "ACTION_REQUIRED"}:
            failed += 1
        else:
            pending += 1
    state = "failure" if failed else "pending" if pending else "success"
    return {"present": True, "state": state, "total": len(checks), "failed": failed, "pending": pending}


def analyze_pull_request(repo: str | Path, number: int) -> dict[str, Any]:
    if number <= 0:
        raise WorkbenchError("pull-request number must be a positive integer")
    root = repo_root(repo)
    if shutil.which("gh") is None:
        raise WorkbenchError("GitHub CLI 'gh' is required for PR Intelligence")
    view = run_command(
        ["gh", "pr", "view", str(number), "--json", JSON_FIELDS],
        cwd=root,
        timeout=45,
    )
    if view.returncode != 0:
        raise WorkbenchError(view.stderr.strip() or f"cannot read pull request #{number}")
    try:
        pr = json.loads(view.stdout)
    except json.JSONDecodeError as exc:
        raise WorkbenchError(f"GitHub CLI returned invalid PR JSON: {exc}") from exc

    diff = run_command(["gh", "pr", "diff", str(number)], cwd=root, timeout=60)
    if diff.returncode != 0:
        raise WorkbenchError(diff.stderr.strip() or f"cannot read diff for PR #{number}")

    files = pr.get("files") if isinstance(pr.get("files"), list) else []
    additions = sum(int(item.get("additions") or 0) for item in files if isinstance(item, dict))
    deletions = sum(int(item.get("deletions") or 0) for item in files if isinstance(item, dict))
    risk = classify_pr_risk(files, additions, deletions)
    checks = pr.get("statusCheckRollup") if isinstance(pr.get("statusCheckRollup"), list) else []
    check_state = _check_summary(checks)
    approvals = _distinct_approvals(pr.get("reviews") or [])
    labels = [
        str(item.get("name", "")) for item in (pr.get("labels") or [])
        if isinstance(item, dict) and item.get("name")
    ]

    recommendations: list[str] = []
    if risk["level"] in {"high", "critical"}:
        recommendations.append("Require an explicit owner review for every sensitive path.")
    if not check_state["present"] or check_state["state"] != "success":
        recommendations.append("Do not treat CI as green until every required check is present and successful.")
    if approvals < 1:
        recommendations.append("Obtain at least one human approval on the current head revision.")
    if any("migration" in path.lower() for path in [str(item.get("path", "")) for item in files if isinstance(item, dict)]):
        recommendations.append("Review migration ordering, rollback strategy and backward compatibility.")
    if not recommendations:
        recommendations.append("Review the final diff and preserve the repository's normal merge gates.")

    return {
        "schema": "sam.workbench.pr-intelligence.v1",
        "repository": str(root),
        "pull_request": {
            "number": pr.get("number", number),
            "title": pr.get("title", ""),
            "url": pr.get("url", ""),
            "state": pr.get("state", "unknown"),
            "is_draft": bool(pr.get("isDraft")),
            "base_branch": pr.get("baseRefName", ""),
            "head_branch": pr.get("headRefName", ""),
            "base_revision": pr.get("baseRefOid", ""),
            "head_revision": pr.get("headRefOid", ""),
            "labels": labels,
        },
        "risk": risk,
        "checks": check_state,
        "human_approvals": approvals,
        "recommendations": recommendations,
        "diff_bytes": len(diff.stdout.encode("utf-8")),
        "side_effects": [],
        "merge_action": "none",
    }
