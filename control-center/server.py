#!/usr/bin/env python3
"""Local SAM Control Center API. GitHub credentials remain inside gh CLI."""
from __future__ import annotations

import base64
import json
import os
import re
import shutil
import sqlite3
import subprocess
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, quote, urlsplit

ROOT = Path(__file__).resolve().parents[1]
WEB = Path(__file__).resolve().parent
FLEET_FILE = ROOT / ".github" / "federation-repos.json"
STATE_DIR = Path(os.environ.get("SAM_STATE_DIR", str(Path.home() / ".local" / "state" / "sam")))
AUDIT_DB = STATE_DIR / "control-center.sqlite3"
HOST = "127.0.0.1"
PORT = int(os.environ.get("SAM_PORT", "4173"))
CACHE_TTL = 15
CACHE: dict[str, tuple[float, object]] = {}
CACHE_LOCK = threading.Lock()
REPO_RE = re.compile(r"^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$")
RUN_ID_RE = re.compile(r"^[0-9]{1,20}$")
ASSETS = {
    "/": (WEB / "index.html", "text/html; charset=utf-8"),
    "/index.html": (WEB / "index.html", "text/html; charset=utf-8"),
    "/styles.css": (WEB / "styles.css", "text/css; charset=utf-8"),
    "/live.css": (WEB / "live.css", "text/css; charset=utf-8"),
    "/app.js": (WEB / "app.js", "text/javascript; charset=utf-8"),
    "/live-app.js": (WEB / "live-app.js", "text/javascript; charset=utf-8"),
    "/catalog.json": (WEB / "catalog.json", "application/json; charset=utf-8"),
}


class ApiError(Exception):
    def __init__(self, message: str, status: int = 500):
        super().__init__(message)
        self.status = status


def command(args: list[str], timeout: int = 45) -> str:
    try:
        result = subprocess.run(
            args, cwd=ROOT, text=True, capture_output=True,
            timeout=timeout, check=False, env=os.environ.copy()
        )
    except FileNotFoundError as exc:
        raise ApiError("Required command is not installed: " + args[0], 503) from exc
    except subprocess.TimeoutExpired as exc:
        raise ApiError("GitHub command timed out.", 504) from exc
    if result.returncode:
        detail = (result.stderr or result.stdout or "GitHub command failed.").strip()
        raise ApiError(detail[-1600:], 502)
    return result.stdout.strip()


def api(endpoint: str) -> object:
    if not endpoint.startswith("/") or "\n" in endpoint or "\r" in endpoint:
        raise ApiError("Invalid GitHub endpoint.", 400)
    try:
        return json.loads(command(["gh", "api", endpoint]))
    except json.JSONDecodeError as exc:
        raise ApiError("GitHub returned invalid JSON.", 502) from exc


def cache(key: str, loader):
    now = time.monotonic()
    with CACHE_LOCK:
        item = CACHE.get(key)
        if item and now - item[0] < CACHE_TTL:
            return item[1]
    value = loader()
    with CACHE_LOCK:
        CACHE[key] = (now, value)
    return value


def fleet() -> list[str]:
    try:
        data = json.loads(FLEET_FILE.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ApiError("Cannot read SAM fleet configuration: " + str(exc)) from exc
    entries = data.get("repositories") if isinstance(data, dict) else None
    if not isinstance(entries, list):
        raise ApiError("SAM fleet configuration has no repositories list.")
    result: list[str] = []
    seen: set[str] = set()
    for entry in entries:
        if not isinstance(entry, dict) or entry.get("enabled") is not True:
            continue
        repo = entry.get("repo")
        if not isinstance(repo, str) or not REPO_RE.fullmatch(repo):
            raise ApiError("Invalid repository entry in SAM fleet configuration.")
        if repo not in seen:
            seen.add(repo)
            result.append(repo)
    return result


def allowed_repo(value: object) -> str:
    if not isinstance(value, str) or not REPO_RE.fullmatch(value):
        raise ApiError("Repository must use owner/name form.", 400)
    if value not in fleet():
        raise ApiError("Repository is not enabled in the SAM allow-list.", 403)
    return value


def collection(kind: str, repo: str) -> list[dict]:
    endpoints = {
        "pulls": f"/repos/{repo}/pulls?state=open&per_page=100",
        "runs": f"/repos/{repo}/actions/runs?per_page=20",
        "issues": f"/repos/{repo}/issues?state=open&per_page=100",
        "releases": f"/repos/{repo}/releases?per_page=20",
    }
    if kind not in endpoints:
        raise ApiError("Unknown collection.", 404)

    def load():
        payload = api(endpoints[kind])
        if kind == "runs":
            payload = payload.get("workflow_runs", []) if isinstance(payload, dict) else []
        if kind == "issues" and isinstance(payload, list):
            payload = [item for item in payload if isinstance(item, dict) and "pull_request" not in item]
        if not isinstance(payload, list):
            return []
        return [{"_repository": repo, **item} for item in payload if isinstance(item, dict)]

    return cache(kind + ":" + repo, load)


def snapshot(repo: str) -> dict:
    try:
        meta = cache("meta:" + repo, lambda: api(f"/repos/{repo}"))
        pulls = collection("pulls", repo)
        runs = collection("runs", repo)
        failed = sum(
            1 for run in runs
            if run.get("status") == "completed"
            and run.get("conclusion") not in (None, "success", "neutral", "skipped")
        )
        latest = runs[0] if runs else None
        return {
            "repository": repo,
            "name": meta.get("name", repo.split("/", 1)[1]),
            "description": meta.get("description") or "",
            "url": meta.get("html_url", "https://github.com/" + repo),
            "visibility": meta.get("visibility", "unknown"),
            "default_branch": meta.get("default_branch", "main"),
            "archived": bool(meta.get("archived")),
            "pushed_at": meta.get("pushed_at"),
            "open_prs": len(pulls),
            "failed_runs": failed,
            "latest_run": latest,
            "error": None,
        }
    except ApiError as exc:
        return {"repository": repo, "name": repo.split("/", 1)[1], "error": str(exc)}


def overview() -> dict:
    repos = fleet()
    with ThreadPoolExecutor(max_workers=4) as executor:
        rows = list(executor.map(snapshot, repos))
    good = [row for row in rows if not row.get("error")]
    return {
        "repositories": rows,
        "totals": {
            "configured": len(repos),
            "repositories": len(good),
            "open_prs": sum(row["open_prs"] for row in good),
            "failed_runs": sum(row["failed_runs"] for row in good),
        },
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    }


def all_items(kind: str, repo: str | None) -> list[dict]:
    if repo:
        return collection(kind, allowed_repo(repo))
    result: list[dict] = []
    for target in fleet():
        try:
            result.extend(collection(kind, target))
        except ApiError as exc:
            result.append({"_repository": target, "error": str(exc)})
    return result


def queue(mode: str) -> dict:
    if mode not in ("dry-run", "request"):
        raise ApiError("Unknown queue mode.", 400)
    args = [sys.executable, str(ROOT / "tools" / "samctl.py"), "fleet"]
    args.extend(["dry-run"] if mode == "dry-run" else ["request", "--confirm"])
    env = os.environ.copy()
    env["DRY_RUN"] = "1" if mode == "dry-run" else "0"
    try:
        result = subprocess.run(
            args, cwd=ROOT, text=True, capture_output=True,
            timeout=300, check=False, env=env
        )
    except (FileNotFoundError, subprocess.TimeoutExpired) as exc:
        raise ApiError("SAM queue command could not complete: " + str(exc), 504) from exc
    output = (result.stdout or "") + (result.stderr or "")
    if result.returncode:
        raise ApiError(output[-2400:] or "SAM queue command failed.", 502)
    with CACHE_LOCK:
        CACHE.clear()
    return {"mode": mode, "success": True, "output": output[-12000:]}


def retry_run(repo: str, run_id: str) -> dict:
    repo = allowed_repo(repo)
    if not RUN_ID_RE.fullmatch(run_id):
        raise ApiError("Invalid workflow run identifier.", 400)
    data = api(f"/repos/{repo}/actions/runs/{run_id}")
    if not isinstance(data, dict) or data.get("status") != "completed":
        raise ApiError("Workflow run is not completed.", 409)
    if data.get("conclusion") not in ("failure", "timed_out"):
        raise ApiError("Only failed or timed-out runs may be retried.", 409)
    output = command(["gh", "run", "rerun", run_id, "--failed", "-R", repo], timeout=90)
    with CACHE_LOCK:
        CACHE.clear()
    return {"success": True, "repository": repo, "run_id": run_id, "output": output}



BRANCH_RE = re.compile(r"^[A-Za-z0-9._/-]{1,180}$")
LOGIN_RE = re.compile(r"^[A-Za-z0-9-]{1,39}$")
DOC_PATH_RE = re.compile(r"^(?:docs/[A-Za-z0-9._/-]+|README(?:\.[A-Za-z0-9_-]+)?\.md)$")
ALLOWED_ACCESS = {"pull", "triage", "push", "maintain"}


def safe_branch_name(value: object) -> str:
    if not isinstance(value, str) or not BRANCH_RE.fullmatch(value):
        raise ApiError("Invalid branch name.", 400)
    parts = value.split("/")
    if value.startswith("/") or value.endswith("/") or "//" in value or ".." in value or "@{" in value:
        raise ApiError("Branch name is not a valid Git ref.", 400)
    if any(part in ("", ".", "..") or part.startswith(".") or part.endswith(".lock") for part in parts):
        raise ApiError("Branch name contains a reserved Git ref segment.", 400)
    return value


def safe_doc_path(value: object) -> str:
    if not isinstance(value, str) or not DOC_PATH_RE.fullmatch(value):
        raise ApiError("Only Markdown files under docs/ or root README*.md can be edited.", 400)
    if "\\" in value or "\x00" in value or any(part in ("", ".", "..") for part in value.split("/")):
        raise ApiError("Document path contains an unsafe segment.", 400)
    return value


def api_write(method: str, endpoint: str, payload: dict | None = None) -> object:
    if method not in {"POST", "PUT", "PATCH", "DELETE"}:
        raise ApiError("Unsupported GitHub mutation method.", 400)
    if not endpoint.startswith("/") or "\n" in endpoint or "\r" in endpoint:
        raise ApiError("Invalid GitHub API endpoint.", 400)
    try:
        result = subprocess.run(
            ["gh", "api", "--method", method, endpoint, "--input", "-"],
            cwd=ROOT, input=json.dumps(payload or {}, ensure_ascii=False),
            text=True, capture_output=True, timeout=COMMAND_TIMEOUT,
            check=False, env=os.environ.copy(),
        )
    except FileNotFoundError as exc:
        raise ApiError("GitHub CLI is not installed.", 503) from exc
    except subprocess.TimeoutExpired as exc:
        raise ApiError("GitHub mutation timed out; inspect the remote result before retrying.", 504) from exc
    if result.returncode:
        detail = (result.stderr or result.stdout or "GitHub rejected the operation.").strip()
        raise ApiError(detail[-1800:], 502)
    with CACHE_LOCK:
        CACHE.clear()
    if not result.stdout.strip():
        return {"success": True}
    try:
        return json.loads(result.stdout)
    except json.JSONDecodeError:
        return {"success": True}


def record_event(repo: str | None, action: str, target: str,
                 details: dict | None = None) -> bool:
    try:
        STATE_DIR.mkdir(parents=True, exist_ok=True)
        with sqlite3.connect(AUDIT_DB, timeout=5) as db:
            db.execute("""CREATE TABLE IF NOT EXISTS control_center_events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                actor TEXT NOT NULL, repository TEXT, action TEXT NOT NULL,
                target TEXT NOT NULL, details_json TEXT NOT NULL DEFAULT '{}'
            )""")
            actor = "unknown"
            try:
                actor = str(api("/user").get("login") or "unknown")
            except ApiError:
                pass
            db.execute(
                "INSERT INTO control_center_events(actor,repository,action,target,details_json) VALUES(?,?,?,?,?)",
                (actor, repo, action, target, json.dumps(details or {}, ensure_ascii=False)[:4000]),
            )
        return True
    except (OSError, sqlite3.Error) as exc:
        # Do not report a completed GitHub mutation as failed if local receipt storage is unavailable.
        print("[SAM] local operation receipt warning: " + str(exc), file=sys.stderr)
        return False


def audit_events(repo: str | None = None, limit: int = 100) -> list[dict]:
    if not AUDIT_DB.exists():
        return []
    limit = max(1, min(limit, 500))
    with sqlite3.connect(AUDIT_DB, timeout=5) as db:
        db.row_factory = sqlite3.Row
        query = "SELECT * FROM control_center_events"
        params = ()
        if repo:
            query += " WHERE repository=?"
            params = (repo,)
        query += " ORDER BY id DESC LIMIT ?"
        rows = db.execute(query, (*params, limit)).fetchall()
    result = []
    for row in rows:
        item = dict(row)
        try:
            item["details"] = json.loads(item.pop("details_json"))
        except json.JSONDecodeError:
            item["details"] = {}
        result.append(item)
    return result


def branches_for(repo: str) -> list[dict]:
    repo = allowed_repo(repo)
    rows = api(f"/repos/{repo}/branches?per_page=100")
    if not isinstance(rows, list):
        raise ApiError("Invalid branch list returned by GitHub.", 502)
    return [{
        "name": row.get("name"),
        "sha": (row.get("commit") or {}).get("sha"),
        "protected": bool(row.get("protected")),
        "url": f"https://github.com/{repo}/tree/{quote(str(row.get('name') or ''), safe='/')}",
    } for row in rows if isinstance(row, dict)]


def create_branch(repo: str, name: str, base: str) -> dict:
    repo = allowed_repo(repo)
    name = safe_branch_name(name)
    base = safe_branch_name(base)
    meta = api(f"/repos/{repo}")
    if meta.get("archived"):
        raise ApiError("Archived repositories are read-only.", 409)
    if name in {row["name"] for row in branches_for(repo)}:
        raise ApiError("Branch already exists.", 409)
    base_info = api(f"/repos/{repo}/branches/{quote(base, safe='')}")
    sha = (base_info.get("commit") or {}).get("sha")
    if not isinstance(sha, str):
        raise ApiError("Base branch SHA is unavailable.", 502)
    api_write("POST", f"/repos/{repo}/git/refs", {"ref": "refs/heads/" + name, "sha": sha})
    record_event(repo, "branch.create", name, {"base": base, "base_sha": sha})
    return {"success": True, "repository": repo, "branch": name, "base": base, "sha": sha}


def delete_branch(repo: str, name: str) -> dict:
    repo = allowed_repo(repo)
    name = safe_branch_name(name)
    meta = api(f"/repos/{repo}")
    if name == meta.get("default_branch"):
        raise ApiError("The default branch cannot be deleted from SAM.", 409)
    info = api(f"/repos/{repo}/branches/{quote(name, safe='')}")
    if info.get("protected"):
        raise ApiError("Protected branches cannot be deleted from SAM.", 409)
    owner = str((meta.get("owner") or {}).get("login") or repo.split("/", 1)[0])
    open_prs = api(f"/repos/{repo}/pulls?state=open&head={quote(owner + ':' + name, safe='')}&per_page=1")
    if isinstance(open_prs, list) and open_prs:
        raise ApiError("The branch is used by an open pull request; close or retarget the PR first.", 409)
    api_write("DELETE", f"/repos/{repo}/git/refs/heads/{quote(name, safe='')}")
    record_event(repo, "branch.delete", name)
    return {"success": True, "repository": repo, "branch": name}



def compare_branches(repo: str, base: str, head: str) -> dict:
    repo = allowed_repo(repo)
    base = safe_branch_name(base)
    head = safe_branch_name(head)
    result = api(f"/repos/{repo}/compare/{quote(base, safe='')}...{quote(head, safe='')}")
    return {
        "repository": repo, "base": base, "head": head,
        "status": result.get("status"), "ahead_by": result.get("ahead_by"),
        "behind_by": result.get("behind_by"), "total_commits": result.get("total_commits"),
        "files": [{
            "filename": item.get("filename"), "status": item.get("status"),
            "additions": item.get("additions"), "deletions": item.get("deletions"),
            "changes": item.get("changes"),
        } for item in result.get("files", []) if isinstance(item, dict)],
    }

def collaborator_role(row: dict) -> str:
    if isinstance(row.get("role_name"), str):
        return row["role_name"]
    permissions = row.get("permissions") or {}
    for name in ("admin", "maintain", "push", "triage", "pull"):
        if permissions.get(name):
            return name
    return "unknown"


def access_snapshot(repo: str) -> dict:
    repo = allowed_repo(repo)
    meta = api(f"/repos/{repo}")
    default_branch = str(meta.get("default_branch") or "main")
    result = {
        "repository": repo, "default_branch": default_branch,
        "current_user_permissions": meta.get("permissions") or {},
        "settings_url": f"https://github.com/{repo}/settings/access",
        "branch_rules_url": f"https://github.com/{repo}/settings/branches",
    }
    try:
        rows = api(f"/repos/{repo}/collaborators?affiliation=all&per_page=100")
        result["collaborators"] = [{
            "login": row.get("login"), "type": row.get("type"),
            "permission": collaborator_role(row),
        } for row in rows if isinstance(row, dict)] if isinstance(rows, list) else []
        result["collaborators_error"] = None
    except ApiError as exc:
        result["collaborators"] = []
        result["collaborators_error"] = str(exc)
    try:
        result["branch_protection"] = api(f"/repos/{repo}/branches/{quote(default_branch, safe='')}/protection")
        result["branch_protection_error"] = None
    except ApiError as exc:
        result["branch_protection"] = None
        result["branch_protection_error"] = str(exc)
    try:
        rules = api(f"/repos/{repo}/rulesets?per_page=100")
        result["rulesets"] = rules if isinstance(rules, list) else []
        result["rulesets_error"] = None
    except ApiError as exc:
        result["rulesets"] = []
        result["rulesets_error"] = str(exc)
    return result


def change_collaborator(repo: str, username: str, permission: str | None) -> dict:
    repo = allowed_repo(repo)
    if not isinstance(username, str) or not LOGIN_RE.fullmatch(username):
        raise ApiError("Invalid GitHub username.", 400)
    meta = api(f"/repos/{repo}")
    if meta.get("archived"):
        raise ApiError("Archived repositories are read-only.", 409)
    owner = str((meta.get("owner") or {}).get("login") or "")
    actor = str(api("/user").get("login") or "")
    if username.lower() == owner.lower():
        raise ApiError("The repository owner cannot be modified or removed here.", 403)
    if permission is None:
        if username.lower() == actor.lower():
            raise ApiError("SAM will not remove the authenticated operator.", 403)
        api_write("DELETE", f"/repos/{repo}/collaborators/{quote(username, safe='')}")
        action = "access.remove"
        details = {"username": username}
    else:
        if permission not in ALLOWED_ACCESS:
            raise ApiError("Permission must be pull, triage, push, or maintain. Admin grants are blocked.", 400)
        api_write("PUT", f"/repos/{repo}/collaborators/{quote(username, safe='')}", {"permission": permission})
        action = "access.invite_or_update"
        details = {"username": username, "permission": permission}
    record_event(repo, action, username, details)
    return {"success": True, "repository": repo, "username": username, "permission": permission}


def workflows_for(repo: str) -> list[dict]:
    repo = allowed_repo(repo)
    payload = api(f"/repos/{repo}/actions/workflows?per_page=100")
    rows = payload.get("workflows", []) if isinstance(payload, dict) else []
    return [{
        "id": row.get("id"), "name": row.get("name"), "path": row.get("path"),
        "state": row.get("state"), "url": row.get("html_url"),
        "updated_at": row.get("updated_at"),
    } for row in rows if isinstance(row, dict)]


def dispatch_workflow(repo: str, workflow_id: str, branch: str, inputs: dict) -> dict:
    repo = allowed_repo(repo)
    if not re.fullmatch(r"[0-9]{1,20}", workflow_id):
        raise ApiError("Workflow ID must be numeric.", 400)
    branch = safe_branch_name(branch)
    if not isinstance(inputs, dict) or len(inputs) > 20:
        raise ApiError("Workflow inputs must contain at most 20 fields.", 400)
    clean = {}
    for key, value in inputs.items():
        if not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", str(key)) or not isinstance(value, str) or len(value) > 512:
            raise ApiError("Invalid workflow input.", 400)
        clean[str(key)] = value
    workflow = api(f"/repos/{repo}/actions/workflows/{workflow_id}")
    if workflow.get("state") != "active":
        raise ApiError("Only active workflows may be dispatched.", 409)
    path = str(workflow.get("path") or "")
    if not path.startswith(".github/workflows/") or ".." in path.split("/"):
        raise ApiError("GitHub returned an unsafe workflow path.", 502)
    api(f"/repos/{repo}/branches/{quote(branch, safe='')}")
    raw = api(f"/repos/{repo}/contents/{quote(path, safe='/')}?ref={quote(branch, safe='')}")
    try:
        source = base64.b64decode(raw.get("content", "")).decode("utf-8")
    except (ValueError, UnicodeDecodeError) as exc:
        raise ApiError("Cannot inspect workflow trigger definition.", 502) from exc
    dispatchable = (
        re.search(r"(?m)^\s{2}workflow_dispatch\s*:", source) is not None
        or re.search(r"(?m)^on:\s*workflow_dispatch\s*$", source) is not None
        or re.search(r"(?m)^on:\s*\[.*\bworkflow_dispatch\b.*\]", source) is not None
    )
    if not dispatchable:
        raise ApiError("This workflow does not declare workflow_dispatch.", 409)
    api_write("POST", f"/repos/{repo}/actions/workflows/{workflow_id}/dispatches",
              {"ref": branch, "inputs": clean})
    record_event(repo, "workflow.dispatch", workflow_id,
                 {"branch": branch, "workflow": workflow.get("name"), "input_names": sorted(clean)})
    return {"success": True, "repository": repo, "workflow": workflow.get("name"), "branch": branch}


def safe_workflow_path(value: object) -> str:
    if not isinstance(value, str) or not re.fullmatch(r"\.github/workflows/[A-Za-z0-9._/-]+\.(?:yml|yaml)", value):
        raise ApiError("Only existing or new YAML files under .github/workflows/ may be edited.", 400)
    if "\\" in value or "\x00" in value or any(part in ("", ".", "..") for part in value.split("/")):
        raise ApiError("Workflow path contains an unsafe segment.", 400)
    return value


def workflow_source(repo: str, path: str) -> dict:
    repo = allowed_repo(repo)
    path = safe_workflow_path(path)
    meta = api(f"/repos/{repo}")
    branch = str(meta.get("default_branch") or "main")
    raw = api(f"/repos/{repo}/contents/{quote(path, safe='/')}?ref={quote(branch, safe='')}")
    try:
        content = base64.b64decode(raw.get("content", "")).decode("utf-8")
    except (ValueError, UnicodeDecodeError) as exc:
        raise ApiError("Workflow source is not valid UTF-8.", 502) from exc
    if len(content.encode("utf-8")) > 200000:
        raise ApiError("Workflow source exceeds the 200 KB editor limit.", 413)
    return {"repository": repo, "path": path, "branch": branch, "sha": raw.get("sha"), "content": content}


def change_workflow_file(repo: str, path: str, title: str, body: str, content: str) -> dict:
    repo = allowed_repo(repo)
    path = safe_workflow_path(path)
    if not isinstance(title, str) or not 8 <= len(title.strip()) <= 120:
        raise ApiError("Workflow PR title must be 8–120 characters.", 400)
    if not isinstance(body, str) or len(body) > 10000:
        raise ApiError("Workflow PR description is too long.", 400)
    if not isinstance(content, str) or not content.strip() or len(content.encode("utf-8")) > 200000:
        raise ApiError("Workflow YAML must be non-empty and at most 200 KB.", 413)
    meta = api(f"/repos/{repo}")
    if meta.get("archived"):
        raise ApiError("Archived repositories are read-only.", 409)
    base = str(meta.get("default_branch") or "main")
    base_ref = api(f"/repos/{repo}/git/ref/heads/{quote(base, safe='')}")
    base_sha = (base_ref.get("object") or {}).get("sha")
    if not isinstance(base_sha, str):
        raise ApiError("Default branch head is unavailable.", 502)
    prior_sha = None
    try:
        previous = api(f"/repos/{repo}/contents/{quote(path, safe='/')}?ref={quote(base, safe='')}")
        prior_sha = previous.get("sha")
        old_content = base64.b64decode(previous.get("content", "")).decode("utf-8")
        if old_content == content:
            raise ApiError("Workflow content has not changed.", 409)
    except ApiError as exc:
        if "404" not in str(exc):
            raise
    branch = "sam/workflows/" + time.strftime("%Y%m%d-%H%M%S", time.gmtime()) + "-" + str(time.time_ns())[-10:]
    api_write("POST", f"/repos/{repo}/git/refs", {"ref": "refs/heads/" + branch, "sha": base_sha})
    payload = {
        "message": "ci: " + title.strip(),
        "content": base64.b64encode(content.encode("utf-8")).decode("ascii"),
        "branch": branch,
    }
    if prior_sha:
        payload["sha"] = prior_sha
    api_write("PUT", f"/repos/{repo}/contents/{quote(path, safe='/')}", payload)
    note = "Prepared by SAM Control Center as a Draft Pull Request. Workflow code is not enabled or merged by this operation."
    pr = api_write("POST", f"/repos/{repo}/pulls", {
        "title": title.strip(),
        "body": (body.strip() + "\n\n" if body.strip() else "") + note,
        "head": branch, "base": base, "draft": True, "maintainer_can_modify": True,
    })
    record_event(repo, "workflow.change_pr", path,
                 {"branch": branch, "pull_request": pr.get("number"), "document_sha": prior_sha})
    return {"success": True, "repository": repo, "path": path, "branch": branch,
            "pull_request": pr.get("number"), "url": pr.get("html_url"), "draft": True}


def toggle_workflow(repo: str, workflow_id: str, enabled: bool) -> dict:
    repo = allowed_repo(repo)
    if not re.fullmatch(r"[0-9]{1,20}", workflow_id):
        raise ApiError("Workflow ID must be numeric.", 400)
    workflow = api(f"/repos/{repo}/actions/workflows/{workflow_id}")
    policy_file = ROOT / ".github" / "auto-merge-omega-policy.v1.json"
    try:
        policy = json.loads(policy_file.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ApiError("Cannot read required workflow policy; refusing to change state.", 503) from exc
    if not enabled and workflow.get("name") in policy.get("required_workflows", []):
        raise ApiError("A workflow required by Auto-Merge policy cannot be disabled in SAM.", 403)
    action = "enable" if enabled else "disable"
    api_write("PUT", f"/repos/{repo}/actions/workflows/{workflow_id}/{action}")
    record_event(repo, "workflow." + action, workflow_id, {"name": workflow.get("name")})
    return {"success": True, "repository": repo, "workflow": workflow.get("name"), "enabled": enabled}


def cancel_workflow_run(repo: str, run_id: str) -> dict:
    repo = allowed_repo(repo)
    if not re.fullmatch(r"[0-9]{1,20}", run_id):
        raise ApiError("Invalid workflow run ID.", 400)
    run = api(f"/repos/{repo}/actions/runs/{run_id}")
    if run.get("status") not in {"queued", "in_progress", "waiting", "pending"}:
        raise ApiError("Only queued or running jobs can be cancelled.", 409)
    api_write("POST", f"/repos/{repo}/actions/runs/{run_id}/cancel", {})
    record_event(repo, "workflow.cancel", run_id, {"name": run.get("name")})
    return {"success": True, "repository": repo, "run_id": run_id}


def review_snapshot(repo: str, pr_number: int) -> dict:
    repo = allowed_repo(repo)
    if not isinstance(pr_number, int) or pr_number < 1:
        raise ApiError("Invalid pull request number.", 400)
    pr = api(f"/repos/{repo}/pulls/{pr_number}")
    reviews = api(f"/repos/{repo}/pulls/{pr_number}/reviews?per_page=100")
    comments = api(f"/repos/{repo}/pulls/{pr_number}/comments?per_page=100")
    try:
        threads = review_threads(repo, pr_number)
        thread_error = None
    except ApiError as exc:
        threads = {"threads": [], "truncated": False}
        thread_error = str(exc)
    return {
        "repository": repo, "number": pr_number, "title": pr.get("title"),
        "state": pr.get("state"), "draft": pr.get("draft"),
        "author": (pr.get("user") or {}).get("login"),
        "head_sha": (pr.get("head") or {}).get("sha"),
        "requested_reviewers": [x.get("login") for x in pr.get("requested_reviewers", [])],
        "reviews": reviews if isinstance(reviews, list) else [],
        "inline_comments": comments if isinstance(comments, list) else [],
        "review_threads": threads.get("threads", []),
        "review_threads_truncated": threads.get("truncated", False),
        "review_threads_error": thread_error,
        "url": pr.get("html_url"),
    }


def graphql(query: str, variables: dict) -> dict:
    args = ["gh", "api", "graphql", "-f", "query=" + query]
    for key, value in variables.items():
        if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", str(key)):
            raise ApiError("Invalid GraphQL variable name.", 400)
        args.extend(["-F", str(key) + "=" + str(value)])
    try:
        payload = json.loads(command(args))
    except json.JSONDecodeError as exc:
        raise ApiError("GitHub GraphQL returned invalid JSON.", 502) from exc
    if payload.get("errors"):
        messages = "; ".join(str(item.get("message") or "GraphQL error") for item in payload["errors"])
        raise ApiError(messages, 502)
    data = payload.get("data")
    if not isinstance(data, dict):
        raise ApiError("GitHub GraphQL response has no data.", 502)
    return data


def review_threads(repo: str, pr_number: int) -> dict:
    repo = allowed_repo(repo)
    if not isinstance(pr_number, int) or pr_number < 1:
        raise ApiError("Invalid pull request number.", 400)
    owner, name = repo.split("/", 1)
    query = """
    query SamPullReviewThreads($owner: String!, $name: String!, $number: Int!) {
      repository(owner: $owner, name: $name) {
        pullRequest(number: $number) {
          reviewThreads(first: 100) {
            nodes {
              id
              isResolved
              path
              line
              comments(first: 100) {
                nodes {
                  author { login }
                  body
                  url
                  createdAt
                }
              }
            }
            pageInfo { hasNextPage }
          }
        }
      }
    }
    """
    data = graphql(query, {"owner": owner, "name": name, "number": pr_number})
    pr = (data.get("repository") or {}).get("pullRequest") or {}
    connection = pr.get("reviewThreads") or {}
    return {"threads": connection.get("nodes", []), "truncated": bool((connection.get("pageInfo") or {}).get("hasNextPage"))}


def set_review_thread(repo: str, pr_number: int, thread_id: str, resolved: bool) -> dict:
    repo = allowed_repo(repo)
    if not isinstance(pr_number, int) or pr_number < 1:
        raise ApiError("Invalid pull request number.", 400)
    if not isinstance(thread_id, str) or not re.fullmatch(r"[A-Za-z0-9_:-]{10,160}", thread_id):
        raise ApiError("Invalid review thread ID.", 400)
    current = review_threads(repo, pr_number)
    thread = next((item for item in current["threads"] if item.get("id") == thread_id), None)
    if not thread:
        raise ApiError("Review thread was not found in the selected pull request.", 404)
    if bool(thread.get("isResolved")) == resolved:
        return {"success": True, "unchanged": True, "resolved": resolved}
    mutation = "resolveReviewThread" if resolved else "unresolveReviewThread"
    query = """
    mutation SamSetReviewThread($threadId: ID!) {
      %s(input: {threadId: $threadId}) {
        thread { id isResolved }
      }
    }
    """ % mutation
    data = graphql(query, {"threadId": thread_id})
    record_event(repo, "review.thread.resolve" if resolved else "review.thread.unresolve",
                 str(pr_number), {"thread_id": thread_id})
    return {"success": True, "resolved": resolved, "result": data}

def submit_review(repo: str, pr_number: int, action: str, body: str) -> dict:
    repo = allowed_repo(repo)
    if not isinstance(pr_number, int) or pr_number < 1:
        raise ApiError("Invalid pull request number.", 400)
    if action not in {"APPROVE", "COMMENT", "REQUEST_CHANGES"}:
        raise ApiError("Unsupported review decision.", 400)
    if not isinstance(body, str) or len(body) > 10000:
        raise ApiError("Review comment is too long.", 400)
    if action in {"COMMENT", "REQUEST_CHANGES"} and len(body.strip()) < 8:
        raise ApiError("A meaningful review explanation is required.", 400)
    pr = api(f"/repos/{repo}/pulls/{pr_number}")
    if pr.get("state") != "open" or pr.get("merged"):
        raise ApiError("Only open pull requests can be reviewed.", 409)
    actor = str(api("/user").get("login") or "")
    author = str((pr.get("user") or {}).get("login") or "")
    if action == "APPROVE" and actor.lower() == author.lower():
        raise ApiError("A PR author cannot approve their own pull request.", 403)
    sha = (pr.get("head") or {}).get("sha")
    if not isinstance(sha, str):
        raise ApiError("Current PR head SHA is unavailable.", 502)
    result = api_write("POST", f"/repos/{repo}/pulls/{pr_number}/reviews",
                       {"event": action, "body": body, "commit_id": sha})
    record_event(repo, "review." + action.lower(), str(pr_number),
                 {"head_sha": sha, "author": author})
    return {"success": True, "repository": repo, "pr_number": pr_number,
            "action": action, "head_sha": sha, "result": result}


def request_reviewers(repo: str, pr_number: int, reviewers: list, teams: list) -> dict:
    repo = allowed_repo(repo)
    if not isinstance(pr_number, int) or pr_number < 1:
        raise ApiError("Invalid pull request number.", 400)
    if not isinstance(reviewers, list) or not isinstance(teams, list) or len(reviewers) + len(teams) == 0:
        raise ApiError("At least one reviewer or team is required.", 400)
    if len(reviewers) + len(teams) > 15:
        raise ApiError("At most 15 reviewers and teams can be requested.", 400)
    if any(not isinstance(x, str) or not LOGIN_RE.fullmatch(x) for x in reviewers):
        raise ApiError("Invalid reviewer login.", 400)
    if any(not isinstance(x, str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,100}", x) for x in teams):
        raise ApiError("Invalid team slug.", 400)
    api_write("POST", f"/repos/{repo}/pulls/{pr_number}/requested_reviewers",
              {"reviewers": reviewers, "team_reviewers": teams})
    record_event(repo, "review.request", str(pr_number), {"reviewers": reviewers, "teams": teams})
    return {"success": True, "repository": repo, "pr_number": pr_number}


def remove_reviewers(repo: str, pr_number: int, reviewers: list, teams: list) -> dict:
    repo = allowed_repo(repo)
    if not isinstance(pr_number, int) or pr_number < 1:
        raise ApiError("Invalid pull request number.", 400)
    if not isinstance(reviewers, list) or not isinstance(teams, list) or len(reviewers) + len(teams) == 0:
        raise ApiError("At least one reviewer or team is required.", 400)
    if any(not isinstance(x, str) or not LOGIN_RE.fullmatch(x) for x in reviewers):
        raise ApiError("Invalid reviewer login.", 400)
    if any(not isinstance(x, str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,100}", x) for x in teams):
        raise ApiError("Invalid team slug.", 400)
    api_write("DELETE", f"/repos/{repo}/pulls/{pr_number}/requested_reviewers",
              {"reviewers": reviewers, "team_reviewers": teams})
    record_event(repo, "review.remove_request", str(pr_number),
                 {"reviewers": reviewers, "teams": teams})
    return {"success": True, "repository": repo, "pr_number": pr_number}


def create_issue(repo: str, title: str, body: str, labels: list, assignees: list) -> dict:
    repo = allowed_repo(repo)
    if not isinstance(title, str) or not title.strip() or len(title.strip()) > 200:
        raise ApiError("Issue title must be 1–200 characters.", 400)
    if not isinstance(body, str) or len(body) > 60000:
        raise ApiError("Issue body is too long.", 400)
    if not isinstance(labels, list) or any(not isinstance(x, str) or not x.strip() or len(x) > 50 for x in labels):
        raise ApiError("Issue labels must be a list of non-empty names.", 400)
    if not isinstance(assignees, list) or any(not isinstance(x, str) or not LOGIN_RE.fullmatch(x) for x in assignees):
        raise ApiError("Issue assignees must be valid GitHub usernames.", 400)
    if len(labels) > 20 or len(assignees) > 10:
        raise ApiError("Too many labels or assignees.", 400)
    meta = api(f"/repos/{repo}")
    if meta.get("archived"):
        raise ApiError("Archived repositories are read-only.", 409)
    result = api_write("POST", f"/repos/{repo}/issues", {
        "title": title.strip(), "body": body, "labels": labels, "assignees": assignees
    })
    record_event(repo, "issue.create", str(result.get("number") or "new"),
                 {"title": title.strip(), "labels": labels, "assignees": assignees})
    return {"success": True, "repository": repo, "number": result.get("number"),
            "title": result.get("title"), "url": result.get("html_url")}


def update_issue_fields(repo: str, issue_number: int, title: str | None,
                        body: str | None, state: str | None,
                        labels: list | None, assignees: list | None) -> dict:
    repo = allowed_repo(repo)
    if not isinstance(issue_number, int) or issue_number < 1:
        raise ApiError("Invalid issue number.", 400)
    current = api(f"/repos/{repo}/issues/{issue_number}")
    if "pull_request" in current:
        raise ApiError("This number is a pull request. Use PR management controls.", 409)
    if current.get("state") not in {"open", "closed"}:
        raise ApiError("Issue state is unavailable.", 502)
    payload = {}
    if title is not None:
        if not isinstance(title, str) or not title.strip() or len(title.strip()) > 200:
            raise ApiError("Issue title must be 1–200 characters.", 400)
        payload["title"] = title.strip()
    if body is not None:
        if not isinstance(body, str) or len(body) > 60000:
            raise ApiError("Issue body is too long.", 400)
        payload["body"] = body
    if state is not None:
        if state not in {"open", "closed"}:
            raise ApiError("Issue state must be open or closed.", 400)
        payload["state"] = state
    if labels is not None:
        if not isinstance(labels, list) or len(labels) > 20 or any(not isinstance(x, str) or not x.strip() or len(x) > 50 for x in labels):
            raise ApiError("Invalid issue label set.", 400)
        payload["labels"] = labels
    if assignees is not None:
        if not isinstance(assignees, list) or len(assignees) > 10 or any(not isinstance(x, str) or not LOGIN_RE.fullmatch(x) for x in assignees):
            raise ApiError("Invalid issue assignee set.", 400)
        payload["assignees"] = assignees
    if not payload:
        raise ApiError("No issue fields were supplied.", 400)
    result = api_write("PATCH", f"/repos/{repo}/issues/{issue_number}", payload)
    record_event(repo, "issue.update", str(issue_number),
                 {"fields": sorted(payload), "state": payload.get("state")})
    return {"success": True, "repository": repo, "number": issue_number,
            "title": result.get("title"), "state": result.get("state")}


def comment_issue(repo: str, issue_number: int, body: str) -> dict:
    repo = allowed_repo(repo)
    if not isinstance(issue_number, int) or issue_number < 1:
        raise ApiError("Invalid issue or PR number.", 400)
    if not isinstance(body, str) or not 1 <= len(body.strip()) <= 10000:
        raise ApiError("Comment must be 1–10,000 characters.", 400)
    issue = api(f"/repos/{repo}/issues/{issue_number}")
    if issue.get("state") != "open":
        raise ApiError("Comments can be added only to open issues or pull requests.", 409)
    result = api_write("POST", f"/repos/{repo}/issues/{issue_number}/comments", {"body": body})
    record_event(repo, "issue.comment", str(issue_number), {"comment_id": result.get("id")})
    return {"success": True, "repository": repo, "number": issue_number,
            "comment_id": result.get("id"), "url": result.get("html_url")}


def update_pull_metadata(repo: str, pr_number: int, title: str | None,
                         body: str | None, state: str | None, base: str | None) -> dict:
    repo = allowed_repo(repo)
    if not isinstance(pr_number, int) or pr_number < 1:
        raise ApiError("Invalid pull request number.", 400)
    current = api(f"/repos/{repo}/pulls/{pr_number}")
    if current.get("merged"):
        raise ApiError("Merged pull requests are immutable in SAM.", 409)
    payload = {}
    if title is not None:
        if not isinstance(title, str) or not title.strip() or len(title.strip()) > 256:
            raise ApiError("PR title must be 1–256 characters.", 400)
        payload["title"] = title.strip()
    if body is not None:
        if not isinstance(body, str) or len(body) > 60000:
            raise ApiError("PR body is too long.", 400)
        payload["body"] = body
    if state is not None:
        if state not in {"open", "closed"}:
            raise ApiError("PR state must be open or closed.", 400)
        payload["state"] = state
    if base is not None:
        base = safe_branch_name(base)
        api(f"/repos/{repo}/branches/{quote(base, safe='')}")
        payload["base"] = base
    if not payload:
        raise ApiError("No PR metadata fields were supplied.", 400)
    result = api_write("PATCH", f"/repos/{repo}/pulls/{pr_number}", payload)
    record_event(repo, "pull.update", str(pr_number), {"fields": sorted(payload)})
    return {"success": True, "repository": repo, "number": pr_number,
            "title": result.get("title"), "state": result.get("state"), "base": (result.get("base") or {}).get("ref")}


def change_pull_draft_state(repo: str, pr_number: int, ready: bool) -> dict:
    repo = allowed_repo(repo)
    if not isinstance(pr_number, int) or pr_number < 1:
        raise ApiError("Invalid pull request number.", 400)
    pr = api(f"/repos/{repo}/pulls/{pr_number}")
    if pr.get("state") != "open" or pr.get("merged"):
        raise ApiError("Only open, unmerged pull requests can change draft state.", 409)
    node_id = pr.get("node_id")
    if not isinstance(node_id, str):
        raise ApiError("Pull request GraphQL node ID is unavailable.", 502)
    mutation = "markPullRequestReadyForReview" if ready else "convertPullRequestToDraft"
    query = """
    mutation SamChangeDraft($pullRequestId: ID!) {
      %s(input: {pullRequestId: $pullRequestId}) {
        pullRequest { id isDraft }
      }
    }
    """ % mutation
    result = graphql(query, {"pullRequestId": node_id})
    record_event(repo, "pull.ready" if ready else "pull.to_draft", str(pr_number),
                 {"head_sha": (pr.get("head") or {}).get("sha")})
    return {"success": True, "repository": repo, "number": pr_number, "ready": ready, "result": result}


def docs_index(repo: str) -> list[dict]:
    repo = allowed_repo(repo)
    meta = api(f"/repos/{repo}")
    branch = str(meta.get("default_branch") or "main")
    tree = api(f"/repos/{repo}/git/trees/{quote(branch, safe='')}?recursive=1")
    if isinstance(tree, dict) and tree.get("truncated"):
        raise ApiError("GitHub truncated the recursive document tree; use the GitHub file browser for this repository.", 503)
    rows = tree.get("tree", []) if isinstance(tree, dict) else []
    result = []
    for row in rows:
        path = str(row.get("path") or "")
        is_doc = (path.startswith("docs/") and path.lower().endswith(".md")) or (
            "/" not in path and re.fullmatch(r"README(?:\.[A-Za-z0-9_-]+)?\.md", path) is not None
        )
        if row.get("type") == "blob" and is_doc:
            result.append({"path": path, "sha": row.get("sha"), "size": row.get("size"),
                           "url": f"https://github.com/{repo}/blob/{branch}/{quote(path, safe='/')}"})
    return sorted(result, key=lambda item: item["path"].lower())[:500]


def read_doc(repo: str, path: str) -> dict:
    repo = allowed_repo(repo)
    path = safe_doc_path(path)
    meta = api(f"/repos/{repo}")
    branch = str(meta.get("default_branch") or "main")
    raw = api(f"/repos/{repo}/contents/{quote(path, safe='/')}?ref={quote(branch, safe='')}")
    try:
        content = base64.b64decode(raw.get("content", "")).decode("utf-8")
    except (ValueError, UnicodeDecodeError) as exc:
        raise ApiError("Document is not valid UTF-8.", 502) from exc
    if len(content.encode("utf-8")) > 150000:
        raise ApiError("Document exceeds the 150 KB editor limit.", 413)
    return {"repository": repo, "path": path, "branch": branch, "sha": raw.get("sha"), "content": content}


def change_doc(repo: str, path: str, title: str, body: str, content: str) -> dict:
    repo = allowed_repo(repo)
    path = safe_doc_path(path)
    if not isinstance(title, str) or not 8 <= len(title.strip()) <= 120:
        raise ApiError("PR title must be 8–120 characters.", 400)
    if not isinstance(body, str) or len(body) > 10000:
        raise ApiError("PR description is too long.", 400)
    if not isinstance(content, str) or len(content.encode("utf-8")) > 150000:
        raise ApiError("Document exceeds the 150 KB editor limit.", 413)
    meta = api(f"/repos/{repo}")
    if meta.get("archived"):
        raise ApiError("Archived repositories are read-only.", 409)
    base = str(meta.get("default_branch") or "main")
    base_ref = api(f"/repos/{repo}/git/ref/heads/{quote(base, safe='')}")
    base_sha = (base_ref.get("object") or {}).get("sha")
    if not isinstance(base_sha, str):
        raise ApiError("Default branch head is unavailable.", 502)
    prior_sha = None
    try:
        previous = api(f"/repos/{repo}/contents/{quote(path, safe='/')}?ref={quote(base, safe='')}")
        prior_sha = previous.get("sha")
        old_content = base64.b64decode(previous.get("content", "")).decode("utf-8")
        if old_content == content:
            raise ApiError("Document content has not changed.", 409)
    except ApiError as exc:
        if "404" not in str(exc):
            raise
    branch = "sam/docs/" + time.strftime("%Y%m%d-%H%M%S", time.gmtime()) + "-" + str(time.time_ns())[-8:]
    api_write("POST", f"/repos/{repo}/git/refs", {"ref": "refs/heads/" + branch, "sha": base_sha})
    payload = {"message": "docs: " + title.strip(),
               "content": base64.b64encode(content.encode("utf-8")).decode("ascii"),
               "branch": branch}
    if prior_sha:
        payload["sha"] = prior_sha
    api_write("PUT", f"/repos/{repo}/contents/{quote(path, safe='/')}", payload)
    description = body.strip()
    note = "Prepared by SAM Control Center. The default branch remains unchanged until review and merge."
    pr = api_write("POST", f"/repos/{repo}/pulls", {
        "title": title.strip(), "body": (description + "\n\n" if description else "") + note,
        "head": branch, "base": base, "maintainer_can_modify": True,
    })
    record_event(repo, "docs.change_pr", path, {"branch": branch, "pull_request": pr.get("number")})
    return {"success": True, "repository": repo, "path": path, "branch": branch,
            "pull_request": pr.get("number"), "url": pr.get("html_url")}


def safe_tag_name(value: object) -> str:
    if not isinstance(value, str) or not re.fullmatch(r"[A-Za-z0-9._/-]{1,180}", value):
        raise ApiError("Invalid release tag.", 400)
    parts = value.split("/")
    if value.startswith("/") or value.endswith("/") or "//" in value or ".." in value or "@{" in value:
        raise ApiError("Release tag is not a valid Git ref.", 400)
    if any(part in ("", ".", "..") or part.startswith(".") or part.endswith(".lock") for part in parts):
        raise ApiError("Release tag contains a reserved Git ref segment.", 400)
    return value


def create_draft_release(repo: str, tag: str, name: str, body: str, prerelease: bool) -> dict:
    repo = allowed_repo(repo)
    tag = safe_tag_name(tag)
    if not isinstance(name, str) or len(name.strip()) > 200:
        raise ApiError("Release name must be at most 200 characters.", 400)
    if not isinstance(body, str) or len(body) > 60000:
        raise ApiError("Release notes are too long.", 400)
    if not isinstance(prerelease, bool):
        raise ApiError("Prerelease must be true or false.", 400)
    meta = api(f"/repos/{repo}")
    if meta.get("archived"):
        raise ApiError("Archived repositories cannot receive releases.", 409)
    result = api_write("POST", f"/repos/{repo}/releases", {
        "tag_name": tag,
        "target_commitish": meta.get("default_branch") or "main",
        "name": name.strip() or tag,
        "body": body,
        "draft": True,
        "prerelease": prerelease,
    })
    record_event(repo, "release.create_draft", str(result.get("id") or tag),
                 {"tag": tag, "prerelease": prerelease})
    return {"success": True, "repository": repo, "release_id": result.get("id"),
            "tag": result.get("tag_name"), "url": result.get("html_url"), "draft": True}


def publish_release(repo: str, release_id: str) -> dict:
    repo = allowed_repo(repo)
    if not re.fullmatch(r"[0-9]{1,20}", release_id):
        raise ApiError("Invalid release identifier.", 400)
    release = api(f"/repos/{repo}/releases/{release_id}")
    if release.get("draft") is not True:
        raise ApiError("Only draft releases may be published through this action.", 409)
    if release.get("prerelease") and not release.get("tag_name"):
        raise ApiError("Draft release has no valid tag.", 409)
    result = api_write("PATCH", f"/repos/{repo}/releases/{release_id}", {"draft": False})
    record_event(repo, "release.publish", release_id, {"tag": release.get("tag_name")})
    return {"success": True, "repository": repo, "release_id": release_id,
            "tag": release.get("tag_name"), "url": result.get("html_url"), "draft": False}


def local_audit() -> dict:
    output = command([
        sys.executable, str(ROOT / "tools" / "ecosystem_audit.py"),
        "--config", str(FLEET_FILE), "--repos-root", str(ROOT.parent),
        "--stale-days", "90", "--large-object-mib", "10", "--format", "json",
    ], timeout=180)
    try:
        return json.loads(output)
    except json.JSONDecodeError as exc:
        raise ApiError("Fleet audit returned invalid JSON.", 502) from exc


def resource_report() -> dict:
    repos = fleet()
    rows = []
    totals = {"repositories": 0, "configured_repositories": len(repos),
              "repository_size_kib": 0, "open_prs": 0,
              "workflow_runs_sampled": 0, "workflow_wall_seconds_sampled": 0,
              "artifact_count": 0, "artifact_bytes": 0}
    from datetime import datetime
    for repo in repos:
        item = {
            "repository": repo, "size_kib": 0, "open_prs": 0,
            "workflow_runs_sampled": 0, "workflow_wall_seconds_sampled": 0,
            "artifact_count": 0, "artifact_bytes": 0,
            "sample_window_label": "latest 20 workflow runs per repository",
            "errors": [],
        }
        try:
            meta = api(f"/repos/{repo}")
            item["size_kib"] = int(meta.get("size") or 0)
            totals["repositories"] += 1
        except ApiError as exc:
            item["errors"].append("repository: " + str(exc))
            rows.append(item)
            continue
        try:
            item["open_prs"] = len(repo_pulls(repo))
        except ApiError as exc:
            item["errors"].append("pull requests: " + str(exc))
        try:
            runs = repo_runs(repo)
            item["workflow_runs_sampled"] = len(runs)
            for run in runs:
                start = run.get("run_started_at")
                finish = run.get("updated_at") if run.get("status") == "completed" else None
                if start and finish:
                    try:
                        began = datetime.fromisoformat(start.replace("Z", "+00:00"))
                        ended = datetime.fromisoformat(finish.replace("Z", "+00:00"))
                        item["workflow_wall_seconds_sampled"] += max(0, int((ended - began).total_seconds()))
                    except ValueError:
                        continue
        except ApiError as exc:
            item["errors"].append("workflow runs: " + str(exc))
        try:
            artifacts = api(f"/repos/{repo}/actions/artifacts?per_page=100")
            artifact_rows = artifacts.get("artifacts", []) if isinstance(artifacts, dict) else []
            item["artifact_count"] = int(artifacts.get("total_count") or len(artifact_rows))
            item["artifact_bytes"] = sum(
                int(x.get("size_in_bytes") or 0) for x in artifact_rows if isinstance(x, dict)
            )
        except ApiError as exc:
            item["errors"].append("artifacts: " + str(exc))
        rows.append(item)
        for key in ("repository_size_kib", "open_prs", "workflow_runs_sampled",
                    "workflow_wall_seconds_sampled", "artifact_count", "artifact_bytes"):
            source = "size_kib" if key == "repository_size_kib" else key
            totals[key] += item[source]
    return {
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "measurement_note": "Observed GitHub metadata only. Workflow wall time is not billed runner time. Artifact bytes cover the first API page and do not represent total GitHub billing. Repository-level permission failures are shown per row.",
        "totals": totals, "repositories": rows,
    }


class Handler(BaseHTTPRequestHandler):
    server_version = "SAMControlCenter/1.0"

    def log_message(self, fmt: str, *args) -> None:
        print("[SAM] " + (fmt % args))

    def local_host(self) -> None:
        host = self.headers.get("Host", "").lower()
        if host not in (f"127.0.0.1:{PORT}", f"localhost:{PORT}"):
            raise ApiError("SAM accepts local browser connections only.", 403)

    def action_origin(self) -> None:
        self.local_host()
        origin = self.headers.get("Origin", "")
        try:
            parsed = urlsplit(origin)
            origin_port = parsed.port
        except ValueError as exc:
            raise ApiError("Malformed action origin rejected.", 403) from exc
        if (parsed.scheme != "http"
                or parsed.hostname not in ("127.0.0.1", "localhost")
                or origin_port != PORT):
            raise ApiError("Cross-origin action request rejected.", 403)
        if self.headers.get("X-SAM-Action") != "confirm":
            raise ApiError("Explicit SAM action header is required.", 403)
        if self.headers.get_content_type() != "application/json":
            raise ApiError("Actions require application/json.", 415)

    def send_json(self, value: object, status: int = 200) -> None:
        body = json.dumps(value, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(body)

    def fail(self, exc: ApiError) -> None:
        self.send_json({"error": str(exc)}, exc.status)

    def do_GET(self) -> None:
        try:
            self.local_host()
            parsed = urlsplit(self.path)
            route = parsed.path
            query = parse_qs(parsed.query)
            if route == "/api/health":
                try:
                    user = api("/user")
                    self.send_json({"authenticated": True, "login": user.get("login"), "message": "GitHub CLI connected"})
                except ApiError as exc:
                    self.send_json({"authenticated": False, "message": str(exc)}, 503)
                return
            if route == "/api/overview":
                self.send_json(overview())
                return
            if route in ("/api/pulls", "/api/runs", "/api/issues", "/api/releases"):
                repo = query.get("repo", [None])[0]
                self.send_json({"items": all_items(route.rsplit("/", 1)[1], repo)})
                return
            if route == "/api/branches":
                repo = query.get("repo", [None])[0]
                if repo:
                    self.send_json({"items": branches_for(repo)})
                else:
                    items = []
                    for target in fleet():
                        try:
                            items.extend([{"repository": target, **item} for item in branches_for(target)])
                        except ApiError as exc:
                            items.append({"repository": target, "error": str(exc)})
                    self.send_json({"items": items})
                return
            if route == "/api/branches/compare":
                repo = query.get("repo", [None])[0]
                base = query.get("base", [None])[0]
                head = query.get("head", [None])[0]
                if not repo or not base or not head:
                    raise ApiError("Repository, base, and head branch are required.", 400)
                self.send_json(compare_branches(repo, base, head))
                return
            if route == "/api/workflows":
                repo = query.get("repo", [None])[0]
                if repo:
                    self.send_json({"items": workflows_for(repo)})
                else:
                    items = []
                    for target in fleet():
                        try:
                            items.extend([{"repository": target, **item} for item in workflows_for(target)])
                        except ApiError as exc:
                            items.append({"repository": target, "error": str(exc)})
                    self.send_json({"items": items})
                return
            if route == "/api/workflows/source":
                repo = query.get("repo", [None])[0]
                path = query.get("path", [None])[0]
                if not repo or not path:
                    raise ApiError("Repository and workflow path are required.", 400)
                self.send_json(workflow_source(repo, path))
                return
            if route == "/api/access":
                repo = query.get("repo", [None])[0]
                if not repo:
                    raise ApiError("Repository is required for access management.", 400)
                self.send_json(access_snapshot(repo))
                return
            if route == "/api/reviews":
                repo = query.get("repo", [None])[0]
                number = query.get("pr", [None])[0]
                if not repo or not number or not str(number).isdigit():
                    raise ApiError("Repository and PR number are required.", 400)
                self.send_json(review_snapshot(repo, int(number)))
                return
            if route == "/api/docs":
                repo = query.get("repo", [None])[0]
                if repo:
                    self.send_json({"items": docs_index(repo)})
                else:
                    items = []
                    for target in fleet():
                        try:
                            items.extend([{"repository": target, **item} for item in docs_index(target)])
                        except ApiError as exc:
                            items.append({"repository": target, "error": str(exc)})
                    self.send_json({"items": items})
                return
            if route == "/api/docs/content":
                repo = query.get("repo", [None])[0]
                path = query.get("path", [None])[0]
                if not repo or not path:
                    raise ApiError("Repository and document path are required.", 400)
                self.send_json(read_doc(repo, path))
                return
            if route == "/api/audit":
                self.send_json(local_audit())
                return
            if route == "/api/audit/events":
                repo = query.get("repo", [None])[0]
                if repo:
                    repo = allowed_repo(repo)
                self.send_json({"items": audit_events(repo)})
                return
            if route == "/api/resources":
                self.send_json(resource_report())
                return
            if route == "/api/queue/dry-run":
                self.send_json(queue("dry-run"))
                return
            if route == "/api/catalog":
                self.send_json(json.loads((WEB / "catalog.json").read_text(encoding="utf-8")))
                return
            asset = ASSETS.get(route)
            if not asset:
                raise ApiError("Not found.", 404)
            path, mime = asset
            body = path.read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", mime)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.end_headers()
            self.wfile.write(body)
        except ApiError as exc:
            self.fail(exc)
        except (OSError, json.JSONDecodeError) as exc:
            self.fail(ApiError(str(exc), 500))

    def do_POST(self) -> None:
        try:
            self.action_origin()
            try:
                length = int(self.headers.get("Content-Length", "0"))
            except ValueError as exc:
                raise ApiError("Invalid Content-Length header.", 400) from exc
            route_path = urlsplit(self.path).path
            maximum_length = 220000 if route_path in ("/api/docs/change", "/api/workflows/change") else 8192
            if length < 1 or length > maximum_length:
                raise ApiError("Request body exceeds the endpoint size limit.", 413)
            try:
                body = json.loads(self.rfile.read(length))
            except (UnicodeDecodeError, json.JSONDecodeError) as exc:
                raise ApiError("Invalid JSON request body.", 400) from exc
            if not isinstance(body, dict) or body.get("confirm") is not True:
                raise ApiError("Explicit confirmation is required.", 400)
            route = urlsplit(self.path).path
            if route == "/api/queue/request":
                self.send_json(queue("request"))
                return
            if route == "/api/runs/retry-failed":
                self.send_json(retry_run(body.get("repo"), str(body.get("run_id", ""))))
                return
            if route == "/api/runs/cancel":
                self.send_json(cancel_workflow_run(body.get("repo"), str(body.get("run_id", ""))))
                return
            if route == "/api/branches/create":
                self.send_json(create_branch(body.get("repo"), body.get("name"), body.get("base")))
                return
            if route == "/api/branches/delete":
                self.send_json(delete_branch(body.get("repo"), body.get("name")))
                return
            if route == "/api/access/update":
                self.send_json(change_collaborator(body.get("repo"), body.get("username"), body.get("permission")))
                return
            if route == "/api/access/remove":
                self.send_json(change_collaborator(body.get("repo"), body.get("username"), None))
                return
            if route == "/api/workflows/dispatch":
                inputs = body.get("inputs", {})
                self.send_json(dispatch_workflow(body.get("repo"), str(body.get("workflow_id", "")),
                                                 body.get("branch"), inputs))
                return
            if route == "/api/workflows/toggle":
                if not isinstance(body.get("enabled"), bool):
                    raise ApiError("Workflow enabled must be true or false.", 400)
                self.send_json(toggle_workflow(body.get("repo"), str(body.get("workflow_id", "")), body["enabled"]))
                return
            if route == "/api/workflows/change":
                self.send_json(change_workflow_file(body.get("repo"), body.get("path"), body.get("title"),
                                                    body.get("description", ""), body.get("content")))
                return
            if route == "/api/reviews/submit":
                self.send_json(submit_review(body.get("repo"), body.get("pr_number"),
                                             body.get("action"), body.get("review", "")))
                return
            if route == "/api/reviews/thread":
                if not isinstance(body.get("resolved"), bool):
                    raise ApiError("resolved must be true or false.", 400)
                self.send_json(set_review_thread(body.get("repo"), body.get("pr_number"),
                                                 body.get("thread_id"), body["resolved"]))
                return
            if route == "/api/reviews/request":
                self.send_json(request_reviewers(body.get("repo"), body.get("pr_number"),
                                                 body.get("reviewers", []), body.get("teams", [])))
                return
            if route == "/api/reviews/remove-request":
                self.send_json(remove_reviewers(body.get("repo"), body.get("pr_number"),
                                                body.get("reviewers", []), body.get("teams", [])))
                return
            if route == "/api/issues/create":
                self.send_json(create_issue(body.get("repo"), body.get("title"), body.get("body", ""),
                                            body.get("labels", []), body.get("assignees", [])))
                return
            if route == "/api/issues/update":
                self.send_json(update_issue_fields(body.get("repo"), body.get("issue_number"),
                                                   body.get("title"), body.get("body"), body.get("state"),
                                                   body.get("labels"), body.get("assignees")))
                return
            if route == "/api/issues/comment":
                self.send_json(comment_issue(body.get("repo"), body.get("issue_number"), body.get("body", "")))
                return
            if route == "/api/pulls/update":
                self.send_json(update_pull_metadata(body.get("repo"), body.get("pr_number"),
                                                    body.get("title"), body.get("body"), body.get("state"),
                                                    body.get("base")))
                return
            if route == "/api/pulls/draft":
                if not isinstance(body.get("ready"), bool):
                    raise ApiError("ready must be true or false.", 400)
                self.send_json(change_pull_draft_state(body.get("repo"), body.get("pr_number"), body["ready"]))
                return
            if route == "/api/releases/create-draft":
                if not isinstance(body.get("prerelease", False), bool):
                    raise ApiError("prerelease must be true or false.", 400)
                self.send_json(create_draft_release(body.get("repo"), body.get("tag"),
                                                    body.get("name", ""), body.get("body", ""),
                                                    body.get("prerelease", False)))
                return
            if route == "/api/releases/publish":
                self.send_json(publish_release(body.get("repo"), str(body.get("release_id", ""))))
                return
            if route == "/api/docs/change":
                self.send_json(change_doc(body.get("repo"), body.get("path"), body.get("title"),
                                          body.get("description", ""), body.get("content")))
                return
            raise ApiError("Not found.", 404)
        except ApiError as exc:
            self.fail(exc)
        except (OSError, json.JSONDecodeError) as exc:
            self.fail(ApiError(str(exc), 500))


def main() -> int:
    if shutil.which("gh") is None:
        print("Install GitHub CLI and authenticate with gh auth login.", file=sys.stderr)
    try:
        fleet()
    except ApiError as exc:
        print("SAM configuration error: " + str(exc), file=sys.stderr)
        return 2
    server = ThreadingHTTPServer((HOST, PORT), Handler)
    server.daemon_threads = True
    print(f"SAM Control Center is available at http://{HOST}:{PORT}")
    print("Credentials stay inside the local GitHub CLI session; the browser never receives a token.")
    print("Press Ctrl+C to stop.")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nSAM Control Center stopped.")
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
