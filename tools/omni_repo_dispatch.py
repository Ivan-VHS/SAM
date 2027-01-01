#!/usr/bin/env python3
"""Idempotently fan out one OmniRepo task plan to every repository."""

from __future__ import annotations

import argparse
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_PLAN = Path("omni_repo_task_plan.json")
DEFAULT_MAP = ROOT / "portfolio-integration-map.v1.json"
DEFAULT_FLEET = ROOT / ".github" / "federation-repos.json"
API_BASE = "https://api.github.com"
PACKAGE_START = "<!-- omni-repo-task:start -->"
PACKAGE_END = "<!-- omni-repo-task:end -->"
TASK_MARKER = "<!-- omni-repo-task:{task_id} -->"


def load_json(path: Path) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except OSError as exc:
        raise ValueError(f"cannot read {path}: {exc}") from exc
    except json.JSONDecodeError as exc:
        raise ValueError(f"invalid JSON in {path}:{exc.lineno}:{exc.colno}: {exc.msg}") from exc


def non_empty(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def validate_plan(plan: Any, portfolio: Any, fleet: Any) -> list[str]:
    errors: list[str] = []
    if not isinstance(plan, dict):
        return ["task plan root must be an object"]
    if plan.get("schema") != "ivhs.omni-repo-task-plan.v1":
        errors.append("unsupported OmniRepo task plan schema")
    task_id = plan.get("task_id")
    if not non_empty(task_id):
        errors.append("task_id must be non-empty")
    if plan.get("program") != "OmniRepo":
        errors.append("program must be OmniRepo")
    if plan.get("portfolio_count") != 13:
        errors.append("task plan must cover exactly 13 repositories")
    if plan.get("participation_required") is not True:
        errors.append("participation_required must be true")
    forbidden = plan.get("exclusion_outcomes_forbidden")
    if not isinstance(forbidden, list) or not {"not_applicable", "skip", "out_of_scope"}.issubset(set(forbidden)):
        errors.append("task plan must forbid not_applicable, skip and out_of_scope")
    task = plan.get("task")
    if not isinstance(task, dict) or not non_empty(task.get("title")) or not non_empty(task.get("summary")):
        errors.append("task title and summary are required")
    elif not isinstance(task.get("acceptance_criteria"), list) or not task["acceptance_criteria"]:
        errors.append("task acceptance_criteria must be a non-empty list")

    if not isinstance(portfolio, dict) or not isinstance(portfolio.get("repositories"), list):
        return errors + ["portfolio map has no repository array"]
    if not isinstance(fleet, dict) or not isinstance(fleet.get("repositories"), list):
        return errors + ["fleet registry has no repository array"]

    expected = {
        item.get("repository")
        for item in portfolio["repositories"]
        if isinstance(item, dict) and non_empty(item.get("repository"))
    }
    if len(portfolio["repositories"]) != 13:
        errors.append("SAM portfolio map must contain exactly 13 repository records")
    if len(expected) != 13:
        errors.append(f"SAM portfolio must declare 13 unique repositories; found {len(expected)}")
    fleet_by_name: dict[str, dict[str, Any]] = {}
    for item in fleet["repositories"]:
        if not isinstance(item, dict) or not non_empty(item.get("repo")):
            errors.append("fleet contains an invalid repository entry")
            continue
        name = item["repo"]
        if name in fleet_by_name:
            errors.append(f"duplicate fleet repository: {name}")
        fleet_by_name[name] = item
        if item.get("task_dispatch_enabled") is not True:
            errors.append(f"task dispatch is not enabled for {name}")
    if set(fleet_by_name) != expected:
        errors.append(
            "portfolio/fleet mismatch: "
            f"missing={sorted(expected - set(fleet_by_name))}; "
            f"stale={sorted(set(fleet_by_name) - expected)}"
        )

    packages = plan.get("work_packages")
    if not isinstance(packages, list):
        errors.append("work_packages must be an array")
        packages = []
    if len(packages) != 13:
        errors.append(f"task plan must contain 13 work packages; found {len(packages)}")
    seen: set[str] = set()
    for index, package in enumerate(packages):
        label = f"work_packages[{index}]"
        if not isinstance(package, dict):
            errors.append(f"{label} must be an object")
            continue
        repo = package.get("repository")
        if not non_empty(repo):
            errors.append(f"{label}.repository must be non-empty")
            continue
        if repo in seen:
            errors.append(f"duplicate work package for {repo}")
        seen.add(repo)
        if repo not in expected:
            errors.append(f"work package targets a repository outside the portfolio: {repo}")
        if package.get("schema") != "ivhs.omni-repo-task-package.v1":
            errors.append(f"{label} has an unsupported schema")
        if package.get("task_id") != task_id:
            errors.append(f"{label}.task_id mismatch")
        if package.get("portfolio_count") != 13:
            errors.append(f"{label}.portfolio_count must be 13")
        for field in ("role", "task_translation"):
            if not non_empty(package.get(field)):
                errors.append(f"{label}.{field} must be non-empty")
        for field in ("owned_capabilities", "deliverables"):
            values = package.get(field)
            if not isinstance(values, list) or not values or any(not non_empty(value) for value in values):
                errors.append(f"{label}.{field} must be a non-empty string array")
        if isinstance(package.get("deliverables"), list) and len(package["deliverables"]) < 5:
            errors.append(f"{label} must require at least five concrete deliverables")
        if package.get("task") != task:
            errors.append(f"{label}.task must match the shared task")
    if seen != expected:
        errors.append(
            "task plan does not include every portfolio repository: "
            f"missing={sorted(expected - seen)}; extra={sorted(seen - expected)}"
        )
    return errors


def render_issue_body(package: dict[str, Any]) -> str:
    task = package["task"]
    task_id = package["task_id"]
    deliverables = "\n".join(f"- [ ] {item}" for item in package["deliverables"])
    capabilities = "\n".join(f"- {item}" for item in package["owned_capabilities"])
    criteria = "\n".join(f"- [ ] {item}" for item in task["acceptance_criteria"])
    payload = json.dumps(package, ensure_ascii=False, indent=2)
    return (
        f"{TASK_MARKER.format(task_id=task_id)}\n\n"
        f"## Shared task\n\n**{task['title']}**\n\n{task['summary']}\n\n"
        f"## Mandatory repository-native workstream\n\n"
        f"Repository: {package['repository']}\n\n"
        f"Local role: {package['role']}\n\n"
        f"{package['task_translation']}\n\n"
        f"### Owned capabilities\n\n{capabilities}\n\n"
        f"### Required local deliverables\n\n{deliverables}\n\n"
        f"### Acceptance criteria\n\n{criteria}\n\n"
        f"Every repository participates. not_applicable, skip, and out_of_scope are not valid completion outcomes. "
        f"Translate the task into a concrete local artifact without duplicating another repository's source-of-truth implementation.\n\n"
        f"## Machine-readable task package\n\n"
        f"{PACKAGE_START}\n{payload}\n{PACKAGE_END}\n"
    )


class GitHubApi:
    def __init__(self, token: str, api_base: str = API_BASE) -> None:
        self.token = token
        self.api_base = api_base.rstrip("/")

    def request(self, method: str, path: str, payload: dict[str, Any] | None = None) -> dict[str, Any]:
        body = None if payload is None else json.dumps(payload, ensure_ascii=False).encode("utf-8")
        request = urllib.request.Request(
            self.api_base + path,
            data=body,
            method=method,
            headers={
                "Authorization": f"Bearer {self.token}",
                "Accept": "application/vnd.github+json",
                "X-GitHub-Api-Version": "2022-11-28",
                "Content-Type": "application/json",
                "User-Agent": "OmniRepo/1.0",
            },
        )
        try:
            with urllib.request.urlopen(request, timeout=30) as response:
                raw = response.read().decode("utf-8")
        except urllib.error.HTTPError as exc:
            detail = exc.read().decode("utf-8", errors="replace")
            raise RuntimeError(f"GitHub API {method} {path} failed ({exc.code}): {detail}") from exc
        except (urllib.error.URLError, TimeoutError) as exc:
            raise RuntimeError(f"GitHub API {method} {path} failed: {exc}") from exc
        try:
            value = json.loads(raw)
        except json.JSONDecodeError as exc:
            raise RuntimeError(f"GitHub API returned invalid JSON for {method} {path}") from exc
        if not isinstance(value, dict):
            raise RuntimeError(f"GitHub API returned an unexpected response for {method} {path}")
        return value

    def find_issue(self, repository: str, task_id: str) -> dict[str, Any] | None:
        query = f'repo:{repository} is:issue in:body "omni-repo-task:{task_id}"'
        path = "/search/issues?" + urllib.parse.urlencode({"q": query, "per_page": 10})
        result = self.request("GET", path)
        for item in result.get("items", []):
            if isinstance(item, dict) and "pull_request" not in item:
                return item
        return None

    def create_issue(self, repository: str, title: str, body: str) -> dict[str, Any]:
        path = "/repos/" + "/".join(urllib.parse.quote(part, safe="") for part in repository.split("/")) + "/issues"
        return self.request("POST", path, {"title": title[:256], "body": body})


def dispatch(plan: dict[str, Any], api: GitHubApi | None, apply: bool) -> tuple[list[dict[str, Any]], bool]:
    records: list[dict[str, Any]] = []
    failed = False
    for package in plan["work_packages"]:
        repository = package["repository"]
        issue_title = f"[OmniRepo:{package['task_id']}] {package['task']['title']}"
        issue_body = render_issue_body(package)
        if not apply:
            records.append({"repository": repository, "status": "dry-run", "title": issue_title})
            continue
        if api is None:
            raise ValueError("GitHub API client is required for --apply")
        try:
            existing = api.find_issue(repository, package["task_id"])
            if existing:
                records.append({
                    "repository": repository,
                    "status": "already-exists",
                    "number": existing.get("number"),
                    "url": existing.get("html_url"),
                })
                continue
            created = api.create_issue(repository, issue_title, issue_body)
            records.append({
                "repository": repository,
                "status": "created",
                "number": created.get("number"),
                "url": created.get("html_url"),
            })
        except (RuntimeError, ValueError) as exc:
            failed = True
            records.append({"repository": repository, "status": "error", "error": str(exc)})
    return records, failed


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Dispatch a validated OmniRepo task to all 13 repositories.")
    parser.add_argument("--plan", type=Path, default=DEFAULT_PLAN)
    parser.add_argument("--map", type=Path, default=DEFAULT_MAP)
    parser.add_argument("--fleet", type=Path, default=DEFAULT_FLEET)
    parser.add_argument("--apply", action="store_true", help="create GitHub issues; otherwise perform a dry run")
    parser.add_argument("--token-env", default="OMNI_REPO_GH_TOKEN")
    parser.add_argument("--api-base", default=API_BASE, help=argparse.SUPPRESS)
    args = parser.parse_args(argv)
    try:
        plan = load_json(args.plan)
        portfolio = load_json(args.map)
        fleet = load_json(args.fleet)
        errors = validate_plan(plan, portfolio, fleet)
        if errors:
            for error in errors:
                print(f"ERROR: {error}")
            print(f"OMNIREPO DISPATCH: BLOCKED ({len(errors)} error(s))")
            return 1
        token = os.environ.get(args.token_env, "").strip()
        if args.apply and not token:
            print(f"ERROR: {args.token_env} is required for --apply", file=sys.stderr)
            return 2
        api = GitHubApi(token, args.api_base) if args.apply else None
        records, failed = dispatch(plan, api, args.apply)
        for item in records:
            status = item["status"].upper()
            detail = item.get("url") or item.get("title") or item.get("error", "")
            print(f"{status:14} {item['repository']} {detail}")
        print(
            f"OMNIREPO DISPATCH: {'PARTIAL_FAILURE' if failed else 'COMPLETE'} | "
            f"packages={len(records)} | mode={'apply' if args.apply else 'dry-run'}"
        )
        return 1 if failed else 0
    except (OSError, ValueError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
