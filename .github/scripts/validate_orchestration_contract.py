#!/usr/bin/env python3
"""Validate the shared GitHub Actions orchestration contract (stdlib only)."""
from __future__ import annotations

import json
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
GITHUB = ROOT / ".github"
POLICY_PATH = GITHUB / "auto-merge-omega-policy.v1.json"
CONTRACT_PATH = GITHUB / "orchestration-contract.v1.json"
MERGE_PATH = GITHUB / "workflows" / "merge-conveyor.yml"
UPDATER_PATH = GITHUB / "workflows" / "update-behind-pr-branches.yml"
VALIDATOR_WORKFLOW_PATH = GITHUB / "workflows" / "orchestration-contract.yml"
MERGE_SCRIPT_PATH = GITHUB / "auto-merge-omega.sh"


class ContractError(Exception):
    pass


def fail(message: str) -> None:
    raise ContractError(message)


def read_text(path: Path) -> str:
    if not path.is_file():
        fail(f"required file is missing: {path.relative_to(ROOT)}")
    return path.read_text(encoding="utf-8")


def load_json(path: Path) -> dict:
    try:
        value = json.loads(read_text(path))
    except json.JSONDecodeError as exc:
        fail(f"invalid JSON in {path.relative_to(ROOT)}: {exc}")
    if not isinstance(value, dict):
        fail(f"{path.relative_to(ROOT)} must contain a JSON object")
    return value


def unquote(value: str) -> str:
    value = value.strip()
    if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
        return value[1:-1]
    return value


def on_block(text: str) -> str:
    lines = text.splitlines()
    try:
        start = next(i for i, line in enumerate(lines) if line == "on:")
    except StopIteration:
        fail("workflow has no top-level on: block")
    end = len(lines)
    for i in range(start + 1, len(lines)):
        line = lines[i]
        if line and not line.startswith((" ", "\t", "#")):
            end = i
            break
    return "\n".join(lines[start + 1:end]) + "\n"


def event_names(text: str) -> list[str]:
    return re.findall(r"(?m)^  ([A-Za-z0-9_-]+):[ \t]*$", on_block(text))


def event_block(text: str, event: str) -> str:
    block = on_block(text)
    lines = block.splitlines()
    start = None
    for i, line in enumerate(lines):
        if re.fullmatch(rf"  {re.escape(event)}:[ \t]*", line):
            start = i
            break
    if start is None:
        return ""
    end = len(lines)
    for i in range(start + 1, len(lines)):
        if re.match(r"^  [A-Za-z0-9_-]+:[ \t]*$", lines[i]):
            end = i
            break
    return "\n".join(lines[start:end]) + "\n"


def workflow_run_names(text: str) -> list[str]:
    block = event_block(text, "workflow_run")
    names = []
    for line in block.splitlines():
        match = re.match(r"^      -[ \t]+(?:\"([^\"]+)\"|'([^']+)'|(.+?))[ \t]*$", line)
        if match:
            names.append(next(value for value in match.groups() if value is not None).strip())
    return names


def workflow_name(text: str) -> str:
    match = re.search(r"(?m)^name:[ \t]*(.*?)\s*$", text)
    return unquote(match.group(1)) if match else ""


def require(condition: bool, message: str) -> None:
    if not condition:
        fail(message)


def check_policy(policy: dict, contract: dict) -> list[str]:
    require(policy.get("schema_version") == 1, "OMEGA policy schema_version must be 1")
    require(policy.get("base_branch") == contract["default_branch"] == "main",
            "policy and orchestration contract must target main")
    require(policy.get("merge_method") == "squash", "merge_method must remain squash")

    boolean_fields = [
        "require_human_approval",
        "require_copilot_approval",
        "require_branch_protection",
        "allow_branch_protection_bypass",
        "require_current_head_approval",
        "require_resolved_review_threads",
        "include_all_current_head_actions_runs",
        "include_all_current_head_check_runs",
        "include_all_current_head_commit_statuses",
        "allow_fork_prs",
    ]
    for field in boolean_fields:
        require(isinstance(policy.get(field), bool), f"policy field {field} must be an explicit boolean")

    require(policy["require_human_approval"] or policy["require_copilot_approval"],
            "at least one independent review mode must be required")
    require(policy["require_current_head_approval"], "approval must cover the exact current head")
    require(policy["require_resolved_review_threads"], "all review threads must be resolved")
    require(not policy["allow_branch_protection_bypass"], "branch protection bypass is forbidden")
    require(not policy["allow_fork_prs"], "fork-origin PRs must remain excluded")
    for field in (
        "include_all_current_head_actions_runs",
        "include_all_current_head_check_runs",
        "include_all_current_head_commit_statuses",
    ):
        require(policy[field], f"{field} must remain enabled")

    required = policy.get("required_workflows")
    require(isinstance(required, list) and required, "required_workflows must be a non-empty array")
    require(all(isinstance(item, str) and item.strip() for item in required),
            "required_workflows entries must be non-empty strings")
    require(len(required) == len(set(required)), "required_workflows must not contain duplicates")

    script = read_text(MERGE_SCRIPT_PATH)
    require("--match-head-commit" in script, "merge script must enforce an exact-head merge")
    require("HEAD_SHA" in script and "final_" in script,
            "merge script must snapshot and recheck the final PR state")
    require("head_repo" in script.lower() or "head.repo.full_name" in script,
            "merge script must identify and exclude fork-origin heads")
    require("draft PRs are never eligible for auto-merge" in script,
            "merge script must refuse draft PRs")
    if policy["require_human_approval"]:
        require("missing-current-head-human-approval" in script,
                "human-review policy is not enforced by the merge script")
    if policy["require_copilot_approval"]:
        require("missing-current-head-copilot-approval" in script,
                "Copilot-review policy is not enforced by the merge script")
    if policy["require_branch_protection"]:
        require("branch protection" in script.lower(),
                "policy requires branch protection but the merge script has no protection guard")
    return required


def check_workflow_names(required: list[str]) -> None:
    workflow_dir = GITHUB / "workflows"
    files = sorted(list(workflow_dir.glob("*.yml")) + list(workflow_dir.glob("*.yaml")))
    names = {workflow_name(path.read_text(encoding="utf-8")): path.name for path in files}
    missing = [name for name in required if name not in names]
    require(not missing, "required workflow name missing or renamed: " + ", ".join(missing))


def main() -> int:
    contract = load_json(CONTRACT_PATH)
    policy = load_json(POLICY_PATH)
    require(contract.get("schema_version") == 1, "orchestration contract schema_version must be 1")
    require(contract.get("default_branch") == "main", "orchestration default_branch must be main")
    required = check_policy(policy, contract)

    merge_text = read_text(MERGE_PATH)
    merge_events = event_names(merge_text)
    require(workflow_name(merge_text) == "Merge Conveyor", "merge controller workflow name changed")
    require(len(merge_events) == len(set(merge_events)), "merge controller has duplicate top-level event keys")
    for event in ("pull_request_review", "workflow_run", "push", "schedule", "workflow_dispatch"):
        require(event in merge_events, f"merge controller is missing trigger: {event}")
    require("types: [submitted, edited, dismissed]" in event_block(merge_text, "pull_request_review"),
            "merge controller review activity contract changed")
    merge_contract = contract.get("merge_controller", {})
    event_contract = merge_contract.get("events", {})
    require(event_contract.get("pull_request_entrypoint") == "pull_request_review+workflow_run",
            "merge-controller PR entrypoint contract changed")
    require(event_contract.get("pull_request_review") == ["submitted", "edited", "dismissed"],
            "contract review activity list is invalid")
    require(event_contract.get("workflow_run") == "completed",
            "contract workflow_run activity must be completed")
    require(event_contract.get("workflow_run_sources") == "policy.required_workflows",
            "workflow_run sources must be driven by policy.required_workflows")
    require(event_contract.get("push_branch") == "main", "merge controller push branch contract must be main")
    expected_schedule = event_contract.get("schedule")
    require(
        isinstance(expected_schedule, str)
        and re.fullmatch(r"[0-9*/,-]+(?: [0-9*/,-]+){4}", expected_schedule) is not None,
        "merge controller schedule must be a five-field cron expression",
    )
    require(event_contract.get("workflow_dispatch") is True, "manual merge-controller dispatch is required")
    require("types: [completed]" in event_block(merge_text, "workflow_run"),
            "merge controller must process completed workflow runs")
    require(workflow_run_names(merge_text) == required,
            "Merge Conveyor workflow_run sources must exactly match policy.required_workflows")
    require('branches: [main]' in event_block(merge_text, "push"),
            "merge controller push trigger must be scoped to main")
    actual_schedules = re.findall(
        r'(?m)^\s+- cron:\s*["\']([^"\']+)["\']\s*
    require("workflow_dispatch:" in event_block(merge_text, "workflow_dispatch"),
            "merge controller must support manual dispatch")
    require("cancel-in-progress: false" in merge_text,
            "Merge Conveyor must not cancel an in-flight decision for a newer event")
    require("cancel-in-progress: true" not in merge_text,
            "Merge Conveyor cancellation is unsafe for a serialized merge gate")
    require("bash .github/auto-merge-omega.sh" in merge_text,
            "Merge Conveyor must be the sole merge-script execution point")
    require("contents: write" in merge_text and "pull-requests: write" in merge_text,
            "Merge Conveyor is missing the narrow permissions required for verified merges")

    updater_text = read_text(UPDATER_PATH)
    updater_events = event_names(updater_text)
    require(len(updater_events) == len(set(updater_events)),
            "branch updater contains duplicate top-level event keys")
    require(updater_events.count("push") == 1, "branch updater must define exactly one push trigger")
    require("schedule" in updater_events and "workflow_dispatch" in updater_events,
            "branch updater must support schedule and manual dispatch")
    require('branches: [main]' in event_block(updater_text, "push"),
            "branch updater push trigger must be scoped to main")
    require('cron: "*/10 * * * *"' in event_block(updater_text, "schedule"),
            "branch updater schedule must remain */10 minutes")
    require("cancel-in-progress: false" in updater_text,
            "branch updater must serialize updates without cancellation")
    require("actions: write" in updater_text and "contents: write" in updater_text
            and "pull-requests: write" in updater_text,
            "branch updater is missing its narrowly scoped write permissions")
    require("GITHUB_REPOSITORY" in updater_text and "head_repo" in updater_text.lower(),
            "branch updater must restrict changes to same-repository PRs")
    require("draft" in updater_text.lower(), "branch updater must exclude draft PRs")
    require("update-branch" in updater_text, "branch updater must use GitHub's PR update-branch API")
    require("actions/checkout@" not in updater_text,
            "branch updater must not checkout or execute pull-request source")

    validator_workflow = read_text(VALIDATOR_WORKFLOW_PATH)
    validator_events = event_names(validator_workflow)
    require(workflow_name(validator_workflow) == "Orchestration Contract",
            "contract validation workflow name changed")
    require(all(event in validator_events for event in ("pull_request", "push", "workflow_dispatch")),
            "contract validation workflow must run for PR, mainline push and manual dispatch")
    require("python3 .github/scripts/validate_orchestration_contract.py" in validator_workflow,
            "contract validation workflow does not execute the canonical validator")
    require("cancel-in-progress: false" in validator_workflow,
            "required contract validation must not be cancelled by later events")

    check_workflow_names(required)

    # Older Verified Auto-Merge files remain as read-only compatibility gates.
    # All merge mutations belong to Merge Conveyor only.
    verified_path = GITHUB / "workflows" / "verified-auto-merge.yml"
    if verified_path.is_file():
        verified = verified_path.read_text(encoding="utf-8")
        verified_events = event_names(verified)
        require(not ("github.event.workflow_run" in verified and "workflow_run" not in verified_events),
                "Verified Auto-Merge references workflow_run without subscribing to that event")
        for forbidden in (
            "bash .github/auto-merge-omega.sh",
            "gh pr merge",
            "enablePullRequestAutoMerge",
            "contents: write",
            "pull-requests: write",
            "checks: write",
        ):
            require(forbidden not in verified,
                    f"Verified Auto-Merge must be read-only; found forbidden mutation marker: {forbidden}")

    print(
        "[orchestration-contract] PASS "
        f"required_workflows={len(required)} "
        "merge_controller=single "
        "exact_head=true "
        "forks=false "
        "branch_updater=serialized"
    )
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except ContractError as exc:
        print(f"[orchestration-contract] FAIL: {exc}", file=sys.stderr)
        raise SystemExit(1)
,
        event_block(merge_text, "schedule"),
    )
    require(
        actual_schedules == [expected_schedule],
        "merge controller schedule must match orchestration contract",
    )
    require("workflow_dispatch:" in event_block(merge_text, "workflow_dispatch"),
            "merge controller must support manual dispatch")
    require("cancel-in-progress: false" in merge_text,
            "Merge Conveyor must not cancel an in-flight decision for a newer event")
    require("cancel-in-progress: true" not in merge_text,
            "Merge Conveyor cancellation is unsafe for a serialized merge gate")
    require("bash .github/auto-merge-omega.sh" in merge_text,
            "Merge Conveyor must be the sole merge-script execution point")
    require("contents: write" in merge_text and "pull-requests: write" in merge_text,
            "Merge Conveyor is missing the narrow permissions required for verified merges")

    updater_text = read_text(UPDATER_PATH)
    updater_events = event_names(updater_text)
    require(len(updater_events) == len(set(updater_events)),
            "branch updater contains duplicate top-level event keys")
    require(updater_events.count("push") == 1, "branch updater must define exactly one push trigger")
    require("schedule" in updater_events and "workflow_dispatch" in updater_events,
            "branch updater must support schedule and manual dispatch")
    require('branches: [main]' in event_block(updater_text, "push"),
            "branch updater push trigger must be scoped to main")
    require('cron: "*/10 * * * *"' in event_block(updater_text, "schedule"),
            "branch updater schedule must remain */10 minutes")
    require("cancel-in-progress: false" in updater_text,
            "branch updater must serialize updates without cancellation")
    require("actions: write" in updater_text and "contents: write" in updater_text
            and "pull-requests: write" in updater_text,
            "branch updater is missing its narrowly scoped write permissions")
    require("GITHUB_REPOSITORY" in updater_text and "head_repo" in updater_text.lower(),
            "branch updater must restrict changes to same-repository PRs")
    require("draft" in updater_text.lower(), "branch updater must exclude draft PRs")
    require("update-branch" in updater_text, "branch updater must use GitHub's PR update-branch API")
    require("actions/checkout@" not in updater_text,
            "branch updater must not checkout or execute pull-request source")

    validator_workflow = read_text(VALIDATOR_WORKFLOW_PATH)
    validator_events = event_names(validator_workflow)
    require(workflow_name(validator_workflow) == "Orchestration Contract",
            "contract validation workflow name changed")
    require(all(event in validator_events for event in ("pull_request", "push", "workflow_dispatch")),
            "contract validation workflow must run for PR, mainline push and manual dispatch")
    require("python3 .github/scripts/validate_orchestration_contract.py" in validator_workflow,
            "contract validation workflow does not execute the canonical validator")
    require("cancel-in-progress: false" in validator_workflow,
            "required contract validation must not be cancelled by later events")

    check_workflow_names(required)

    # Older Verified Auto-Merge files remain as read-only compatibility gates.
    # All merge mutations belong to Merge Conveyor only.
    verified_path = GITHUB / "workflows" / "verified-auto-merge.yml"
    if verified_path.is_file():
        verified = verified_path.read_text(encoding="utf-8")
        verified_events = event_names(verified)
        require(not ("github.event.workflow_run" in verified and "workflow_run" not in verified_events),
                "Verified Auto-Merge references workflow_run without subscribing to that event")
        for forbidden in (
            "bash .github/auto-merge-omega.sh",
            "gh pr merge",
            "enablePullRequestAutoMerge",
            "contents: write",
            "pull-requests: write",
            "checks: write",
        ):
            require(forbidden not in verified,
                    f"Verified Auto-Merge must be read-only; found forbidden mutation marker: {forbidden}")

    print(
        "[orchestration-contract] PASS "
        f"required_workflows={len(required)} "
        "merge_controller=single "
        "exact_head=true "
        "forks=false "
        "branch_updater=serialized"
    )
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except ContractError as exc:
        print(f"[orchestration-contract] FAIL: {exc}", file=sys.stderr)
        raise SystemExit(1)
