#!/usr/bin/env python3
"""Local, dependency-free OmniRepo participation and evidence gate."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_MANIFEST = ROOT / ".omni-repo" / "manifest.json"
ROSTER_SIZE = 13
DELIVERABLE_COUNT = 5
TASK_MARKER = re.compile(r"<!--\s*omni-repo-task:([a-z0-9][a-z0-9._-]{2,63})\s*-->")
PACKAGE_START = "<!-- omni-repo-task:start -->"
PACKAGE_END = "<!-- omni-repo-task:end -->"


def read_json(path: Path) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except OSError as exc:
        raise ValueError(f"cannot read {path}: {exc}") from exc
    except json.JSONDecodeError as exc:
        raise ValueError(f"invalid JSON in {path}:{exc.lineno}:{exc.colno}: {exc.msg}") from exc


def non_empty(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def validate_manifest(data: Any) -> list[str]:
    errors: list[str] = []
    if not isinstance(data, dict):
        return ["manifest root must be an object"]
    if data.get("schema") != "ivhs.omni-repo-repository.v1":
        errors.append("unsupported OmniRepo repository schema")
    if data.get("program") != "OmniRepo":
        errors.append("program must be OmniRepo")
    if not non_empty(data.get("program_version")):
        errors.append("program_version must be a non-empty string")

    repository = data.get("repository")
    if not isinstance(repository, dict):
        errors.append("repository must be an object")
        repository = {}
    repo_id = repository.get("id")
    full_name = repository.get("full_name")
    if not non_empty(repo_id):
        errors.append("repository.id must be non-empty")
    if not non_empty(full_name) or "/" not in full_name:
        errors.append("repository.full_name must use owner/name form")
    elif non_empty(repo_id):
        expected_id = full_name.rsplit("/", 1)[-1].lower().replace("_", "-")
        if repo_id != expected_id:
            errors.append(f"repository.id must be {expected_id!r} for {full_name}")
    if repository.get("default_branch") != "main":
        errors.append("repository.default_branch must be main")

    contract = data.get("portfolio_contract")
    if not isinstance(contract, dict):
        errors.append("portfolio_contract must be an object")
        contract = {}
    if contract.get("roster_size") != ROSTER_SIZE:
        errors.append(f"portfolio roster_size must be exactly {ROSTER_SIZE}")
    if contract.get("required") is not True:
        errors.append("participation is mandatory")
    if contract.get("participates_in_every_task") is not True:
        errors.append("every repository must participate in every task")
    if contract.get("local_contribution_required") is not True:
        errors.append("every task must produce a local repository contribution")
    forbidden = contract.get("forbidden_outcomes")
    if not isinstance(forbidden, list) or not {"not_applicable", "skip", "out_of_scope"}.issubset(set(forbidden)):
        errors.append("forbidden_outcomes must prohibit not_applicable, skip, and out_of_scope")
    minimum = contract.get("minimum_deliverables")
    if not isinstance(minimum, list) or len(minimum) < DELIVERABLE_COUNT or any(not non_empty(v) for v in minimum):
        errors.append(f"minimum_deliverables must contain at least {DELIVERABLE_COUNT} concrete outputs")

    workstream = data.get("workstream")
    if not isinstance(workstream, dict):
        errors.append("workstream must be an object")
        workstream = {}
    for field in ("domain", "role", "responsibility", "task_translation"):
        if not non_empty(workstream.get(field)):
            errors.append(f"workstream.{field} must be non-empty")
    for field in ("owned_capabilities", "expected_outputs"):
        values = workstream.get(field)
        if not isinstance(values, list) or not values or any(not non_empty(v) for v in values):
            errors.append(f"workstream.{field} must be a non-empty string array")
    expected = workstream.get("expected_outputs")
    if isinstance(expected, list) and len(expected) < DELIVERABLE_COUNT:
        errors.append(f"workstream.expected_outputs must contain at least {DELIVERABLE_COUNT} outputs")
    if isinstance(minimum, list) and isinstance(expected, list) and minimum != expected:
        errors.append("portfolio_contract.minimum_deliverables must match workstream.expected_outputs")
    return errors


def validate_issue_body(body: str, manifest: dict[str, Any]) -> list[str]:
    if PACKAGE_START not in body and PACKAGE_END not in body:
        return ["OmniRepo task issue is missing its machine-readable package"]
    match = re.search(
        re.escape(PACKAGE_START) + r"\s*(\{.*?\})\s*" + re.escape(PACKAGE_END),
        body,
        re.DOTALL,
    )
    if not match:
        return ["OmniRepo task package markers are malformed"]
    try:
        package = json.loads(match.group(1))
    except json.JSONDecodeError as exc:
        return [f"OmniRepo task package JSON is invalid: {exc.msg}"]
    errors: list[str] = []
    repo = manifest.get("repository", {})
    workstream = manifest.get("workstream", {})
    if package.get("schema") != "ivhs.omni-repo-task-package.v1":
        errors.append("unsupported task package schema")
    if package.get("repository") != repo.get("full_name"):
        errors.append("task package targets a different repository")
    if package.get("portfolio_count") != ROSTER_SIZE:
        errors.append(f"task package must include the full {ROSTER_SIZE}-repository portfolio")
    if package.get("role") != workstream.get("role"):
        errors.append("task package role does not match the local repository workstream")
    if package.get("task_translation") != workstream.get("task_translation"):
        errors.append("task package translation does not match the local repository workstream")
    if package.get("owned_capabilities") != workstream.get("owned_capabilities"):
        errors.append("task package capabilities do not match the local repository manifest")
    if package.get("deliverables") != workstream.get("expected_outputs"):
        errors.append("task package deliverables do not match the local repository manifest")
    if not non_empty(package.get("task_id")):
        errors.append("task package task_id must be non-empty")
    if not non_empty(package.get("task_translation")):
        errors.append("task package must define a repository-specific task translation")
    for field in ("owned_capabilities", "deliverables"):
        values = package.get(field)
        if not isinstance(values, list) or not values or any(not non_empty(v) for v in values):
            errors.append(f"task package {field} must be a non-empty string array")
    deliverables = package.get("deliverables")
    if isinstance(deliverables, list) and len(deliverables) < DELIVERABLE_COUNT:
        errors.append(f"task package must require at least {DELIVERABLE_COUNT} deliverables")
    task = package.get("task")
    if not isinstance(task, dict) or not non_empty(task.get("title")) or not non_empty(task.get("summary")):
        errors.append("task package must include a title and summary")
    return errors


def validate_completion_receipt(task_id: str, manifest: dict[str, Any]) -> list[str]:
    repo = manifest.get("repository", {})
    path = ROOT / ".omni-repo" / "evidence" / f"{task_id}.json"
    if not path.is_file():
        return [f"task PR requires completion receipt: {path.relative_to(ROOT)}"]
    try:
        receipt = read_json(path)
    except ValueError as exc:
        return [str(exc)]
    errors: list[str] = []
    if not isinstance(receipt, dict):
        return ["completion receipt root must be an object"]
    if receipt.get("schema") != "ivhs.omni-repo-task-evidence.v1":
        errors.append("unsupported completion receipt schema")
    if receipt.get("task_id") != task_id:
        errors.append("completion receipt task_id mismatch")
    if receipt.get("repository") != repo.get("full_name"):
        errors.append("completion receipt repository mismatch")
    if receipt.get("status") != "completed":
        errors.append("completion receipt status must be completed")
    if not non_empty(receipt.get("contribution_summary")):
        errors.append("completion receipt requires contribution_summary")
    changed = receipt.get("changed_artifacts")
    if not isinstance(changed, list) or not changed:
        errors.append("completion receipt requires changed_artifacts")
    else:
        for item in changed:
            if not non_empty(item):
                errors.append("changed_artifacts entries must be non-empty paths")
            elif not (ROOT / item).exists():
                errors.append(f"declared changed artifact does not exist: {item}")
    checks = receipt.get("checks")
    if not isinstance(checks, list) or not checks:
        errors.append("completion receipt requires at least one check")
    elif not any(isinstance(item, dict) and item.get("result") == "passed" for item in checks):
        errors.append("completion receipt requires at least one passed check")
    evidence = receipt.get("evidence")
    if not isinstance(evidence, list) or not evidence or any(not non_empty(v) for v in evidence):
        errors.append("completion receipt requires reproducible evidence references")
    return errors


def validate_event(event: Any, manifest: dict[str, Any]) -> list[str]:
    if not isinstance(event, dict):
        return ["GitHub event root must be an object"]
    errors: list[str] = []
    issue = event.get("issue")
    if isinstance(issue, dict):
        title = issue.get("title", "")
        body = issue.get("body") or ""
        if isinstance(title, str) and title.startswith("[OmniRepo:"):
            errors.extend(validate_issue_body(body, manifest))
    pull_request = event.get("pull_request")
    if isinstance(pull_request, dict):
        body = pull_request.get("body") or ""
        if isinstance(body, str):
            marker = TASK_MARKER.search(body)
            if marker:
                errors.extend(validate_completion_receipt(marker.group(1), manifest))
    return errors


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate OmniRepo portfolio participation and task evidence.")
    parser.add_argument("--manifest", type=Path, default=DEFAULT_MANIFEST)
    parser.add_argument("--event", type=Path, help="Optional GitHub Actions event JSON.")
    args = parser.parse_args()
    try:
        manifest = read_json(args.manifest)
    except ValueError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    errors = validate_manifest(manifest)
    if args.event:
        try:
            errors.extend(validate_event(read_json(args.event), manifest))
        except ValueError as exc:
            errors.append(str(exc))
    if errors:
        for error in errors:
            print(f"ERROR: {error}")
        print(f"OMNIREPO: FAIL ({len(errors)} error(s))")
        return 1
    repo = manifest["repository"]["full_name"]
    print(f"OMNIREPO: PASS | {repo} | portfolio={ROSTER_SIZE} | mandatory-participation=true")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
