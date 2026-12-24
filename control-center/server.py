#!/usr/bin/env python3
"""Local SAM Control Center API. GitHub credentials remain inside gh CLI."""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

ROOT = Path(__file__).resolve().parents[1]
WEB = Path(__file__).resolve().parent
FLEET_FILE = ROOT / ".github" / "federation-repos.json"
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
            if length < 1 or length > 8192:
                raise ApiError("Request body must be between 1 and 8192 bytes.", 413)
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
