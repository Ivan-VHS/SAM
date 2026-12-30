"""Local MCP bridge for SAM-managed Git worktrees; no arbitrary shell is exposed."""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path, PureWindowsPath
from typing import Any, Callable

PROTOCOL_VERSION = "2025-11-25"
SERVER_NAME = "sam-local-workbench"
SAM_ROOT = Path(__file__).resolve().parents[2]
SECRET_NAMES = {".env", ".env.local", ".env.production", ".env.development", ".env.staging", "id_rsa", "id_ed25519"}
SECRET_SUFFIXES = {".pem", ".p12", ".pfx", ".key"}
MAX_FILE_BYTES = 2 * 1024 * 1024
MAX_OUTPUT = 40_000


def allowed_roots() -> tuple[Path, ...]:
    raw = os.environ.get("SAM_WORKSPACE_ROOTS", "").strip()
    values = [Path(item).expanduser() for item in raw.split(os.pathsep) if item.strip()]
    if not values:
        values = [SAM_ROOT.parent]
    roots: list[Path] = []
    for value in values:
        try:
            root = value.resolve(strict=True)
        except OSError:
            continue
        if root.is_dir() and root not in roots:
            roots.append(root)
    return tuple(roots)


def inside(path: Path, root: Path) -> bool:
    try:
        path.relative_to(root)
        return True
    except ValueError:
        return False


def resolve_repo(value: str) -> Path:
    if not isinstance(value, str) or not value.strip():
        raise ValueError("repo_path must be a non-empty path")
    repo = Path(value).expanduser().resolve(strict=True)
    if not repo.is_dir() or not any(inside(repo, root) for root in allowed_roots()):
        raise ValueError("repository must be a directory inside SAM_WORKSPACE_ROOTS")
    if not (repo / ".git").exists():
        raise ValueError("repository is not a Git working tree")
    return repo


def require_confirmation(args: dict[str, Any]) -> None:
    if args.get("confirmed") is not True:
        raise ValueError("operation requires confirmed=true after reviewing its exact scope")


def git(repo: Path, *args: str, timeout: int = 90) -> str:
    if not args or any(not isinstance(arg, str) or "\x00" in arg for arg in args):
        raise ValueError("invalid Git argument vector")
    run = subprocess.run(["git", *args], cwd=repo, stdin=subprocess.DEVNULL,
                         stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                         encoding="utf-8", errors="replace", timeout=timeout, shell=False)
    output = (run.stdout or "")[-MAX_OUTPUT:]
    if run.returncode:
        raise RuntimeError(f"git {args[0]} failed ({run.returncode}):\n{output}")
    return output


def safe_relative(repo: Path, value: str, *, write: bool = False) -> Path:
    if not isinstance(value, str) or not value.strip():
        raise ValueError("path must be a non-empty repository-relative path")
    rel = Path(value.replace("\\", "/"))
    windows_rel = PureWindowsPath(value)
    if (rel.is_absolute() or windows_rel.is_absolute() or windows_rel.drive
            or any(part.lower() == ".git" or part in ("", ".", "..") for part in rel.parts)):
        raise ValueError("path must be canonical and repository-relative; .git is blocked")
    if rel.name.lower() in SECRET_NAMES or rel.suffix.lower() in SECRET_SUFFIXES:
        raise ValueError("credential and private-key paths are blocked")
    target = repo / rel
    if write:
        cursor = repo
        for part in rel.parts[:-1]:
            cursor = cursor / part
            if cursor.is_symlink():
                raise ValueError("refusing to write through a symlink")
            cursor.mkdir(exist_ok=True)
            cursor = cursor.resolve(strict=True)
            if not inside(cursor, repo):
                raise ValueError("write path escapes the repository")
        if target.is_symlink():
            raise ValueError("refusing to replace a symlink")
        return cursor / rel.name
    resolved = target.resolve(strict=True)
    if not inside(resolved, repo) or not resolved.is_file():
        raise ValueError("requested path is not a regular file inside the repository")
    if resolved.stat().st_size > MAX_FILE_BYTES:
        raise ValueError("file exceeds 2 MiB read limit")
    return resolved


def workspace_list(_: dict[str, Any]) -> dict[str, Any]:
    repos = []
    roots = allowed_roots()
    for root in roots:
        for child in sorted(root.iterdir(), key=lambda item: item.name.casefold()):
            if child.is_dir() and (child / ".git").exists():
                repos.append({"name": child.name, "path": str(child.resolve())})
    return {"roots": [str(root) for root in roots], "repositories": repos}


def git_status(args: dict[str, Any]) -> dict[str, Any]:
    repo = resolve_repo(args.get("repo_path", ""))
    return {"repo_path": str(repo), "branch": git(repo, "branch", "--show-current").strip(),
            "status": git(repo, "status", "--short", "--branch")}


def git_branches(args: dict[str, Any]) -> dict[str, Any]:
    repo = resolve_repo(args.get("repo_path", ""))
    return {"repo_path": str(repo), "branches": git(repo, "branch", "--all", "--no-color")}


def git_log(args: dict[str, Any]) -> dict[str, Any]:
    repo = resolve_repo(args.get("repo_path", ""))
    limit = args.get("limit", 20)
    if not isinstance(limit, int) or isinstance(limit, bool) or not 1 <= limit <= 100:
        raise ValueError("limit must be between 1 and 100")
    return {"repo_path": str(repo), "commits": git(repo, "log", f"-{limit}", "--oneline", "--decorate")}


def git_fetch(args: dict[str, Any]) -> dict[str, Any]:
    repo = resolve_repo(args.get("repo_path", ""))
    return {"repo_path": str(repo), "output": git(repo, "fetch", "--prune", "--all", timeout=300)}


def git_diff(args: dict[str, Any]) -> dict[str, Any]:
    repo = resolve_repo(args.get("repo_path", ""))
    base = args.get("base_ref")
    if base:
        if not isinstance(base, str) or not re.fullmatch(r"[A-Za-z0-9._/@{}-]{1,160}", base) or base.startswith("-"):
            raise ValueError("base_ref contains unsupported characters")
        value = git(repo, "diff", "--no-ext-diff", "--stat", f"{base}...HEAD")
    else:
        value = git(repo, "diff", "--no-ext-diff", "--stat")
    return {"repo_path": str(repo), "diff_stat": value}


def git_branch_create(args: dict[str, Any]) -> dict[str, Any]:
    require_confirmation(args)
    repo = resolve_repo(args.get("repo_path", ""))
    branch, base = args.get("branch"), args.get("base_ref", "HEAD")
    if not isinstance(branch, str) or not branch.strip() or branch.startswith("-"):
        raise ValueError("branch must be a valid branch name")
    if not isinstance(base, str) or not base.strip() or base.startswith("-"):
        raise ValueError("base_ref must be a valid ref")
    git(repo, "check-ref-format", "--branch", branch)
    return {"repo_path": str(repo), "branch": branch, "output": git(repo, "switch", "-c", branch, base)}


def git_pull(args: dict[str, Any]) -> dict[str, Any]:
    require_confirmation(args)
    repo = resolve_repo(args.get("repo_path", ""))
    return {"repo_path": str(repo), "output": git(repo, "pull", "--ff-only", timeout=300)}


def git_stage(args: dict[str, Any]) -> dict[str, Any]:
    require_confirmation(args)
    repo = resolve_repo(args.get("repo_path", ""))
    paths = args.get("paths")
    if not isinstance(paths, list) or not paths or len(paths) > 100:
        raise ValueError("paths must be a non-empty list of at most 100 files")
    checked = []
    for value in paths:
        path = safe_relative(repo, value, write=True)
        if path.exists() and (path.is_dir() or path.is_symlink()):
            raise ValueError("stage exact files, not directories or symlinks")
        checked.append(path.relative_to(repo).as_posix())
    return {"repo_path": str(repo), "staged": checked, "output": git(repo, "add", "--", *checked)}


def git_commit(args: dict[str, Any]) -> dict[str, Any]:
    require_confirmation(args)
    repo = resolve_repo(args.get("repo_path", ""))
    message = args.get("message")
    if not isinstance(message, str) or not message.strip() or len(message) > 200:
        raise ValueError("message must contain 1-200 characters")
    staged = git(repo, "diff", "--cached", "--name-only")
    names = [line.replace("\\", "/") for line in staged.splitlines()]
    if not names:
        raise ValueError("no staged changes to commit")
    for name in names:
        if Path(name).name.lower() in SECRET_NAMES or Path(name).suffix.lower() in SECRET_SUFFIXES:
            raise ValueError("staged set contains a credential/private-key path; unstage it first")
    output = git(repo, "commit", "-m", message, timeout=300)
    return {"repo_path": str(repo), "commit": git(repo, "rev-parse", "HEAD").strip(), "output": output}


def git_push(args: dict[str, Any]) -> dict[str, Any]:
    require_confirmation(args)
    repo = resolve_repo(args.get("repo_path", ""))
    branch = args.get("branch") or git(repo, "branch", "--show-current").strip()
    if not branch or not re.fullmatch(r"[A-Za-z0-9._/@{}-]{1,160}", branch) or branch.startswith("-"):
        raise ValueError("branch is missing or invalid")
    return {"repo_path": str(repo), "branch": branch,
            "output": git(repo, "push", "--set-upstream", "origin", branch, timeout=300)}


def read_file(args: dict[str, Any]) -> dict[str, Any]:
    repo = resolve_repo(args.get("repo_path", ""))
    path = safe_relative(repo, args.get("path", ""))
    content = path.read_text(encoding="utf-8")
    limit = args.get("max_chars", 20_000)
    if not isinstance(limit, int) or isinstance(limit, bool) or not 1 <= limit <= MAX_OUTPUT:
        raise ValueError(f"max_chars must be between 1 and {MAX_OUTPUT}")
    return {"path": path.relative_to(repo).as_posix(), "content": content[:limit], "truncated": len(content) > limit}


def write_file(args: dict[str, Any]) -> dict[str, Any]:
    require_confirmation(args)
    repo = resolve_repo(args.get("repo_path", ""))
    path = safe_relative(repo, args.get("path", ""), write=True)
    content = args.get("content")
    if not isinstance(content, str) or len(content.encode("utf-8")) > MAX_FILE_BYTES:
        raise ValueError("content must be UTF-8 text no larger than 2 MiB")
    fd, temporary = tempfile.mkstemp(prefix=".sam-mcp-", dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as stream:
            stream.write(content)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, path)
    except Exception:
        try:
            os.unlink(temporary)
        except OSError:
            pass
        raise
    return {"path": path.relative_to(repo).as_posix(), "bytes_written": len(content.encode("utf-8"))}


def actuator_status(args: dict[str, Any]) -> dict[str, Any]:
    repo = resolve_repo(args.get("repo_path", str(SAM_ROOT)))
    if repo != SAM_ROOT.resolve():
        raise ValueError("Actuator status only runs against the SAM checkout")
    run = subprocess.run([sys.executable, "-m", "sam", "actuator", "status", "--repo", str(repo), "--format", "json"],
                         cwd=SAM_ROOT, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                         text=True, encoding="utf-8", errors="replace", timeout=60, shell=False)
    output = (run.stdout or "")[-MAX_OUTPUT:]
    if run.returncode:
        raise RuntimeError(f"SAM Actuator status failed: {output}")
    return json.loads(output)


def tool(name: str, description: str, properties: dict[str, Any], required: list[str] | None = None) -> dict[str, Any]:
    return {"name": name, "description": description,
            "inputSchema": {"type": "object", "properties": properties,
                            "required": required or [], "additionalProperties": False}}


def schema_string() -> dict[str, str]:
    return {"type": "string"}


def schema_confirmed() -> dict[str, str]:
    return {"type": "boolean"}


TOOLS = [
    tool("sam_workspace_list", "Discover local Git repositories beneath SAM_WORKSPACE_ROOTS.", {}),
    tool("sam_git_status", "Read current branch and worktree status.", {"repo_path": schema_string()}, ["repo_path"]),
    tool("sam_git_branches", "List local and remote branches.", {"repo_path": schema_string()}, ["repo_path"]),
    tool("sam_git_log", "Read recent commit history.", {"repo_path": schema_string(), "limit": {"type": "integer"}}, ["repo_path"]),
    tool("sam_git_fetch", "Fetch and prune all remote-tracking refs without touching the worktree.", {"repo_path": schema_string()}, ["repo_path"]),
    tool("sam_git_diff", "Return a diffstat for the worktree or a validated base ref.", {"repo_path": schema_string(), "base_ref": schema_string()}, ["repo_path"]),
    tool("sam_git_branch_create", "Create and switch to a local branch. Requires confirmed=true.", {"repo_path": schema_string(), "branch": schema_string(), "base_ref": schema_string(), "confirmed": schema_confirmed()}, ["repo_path", "branch", "confirmed"]),
    tool("sam_git_pull_ff_only", "Fast-forward-only pull; never resets or force-updates. Requires confirmed=true.", {"repo_path": schema_string(), "confirmed": schema_confirmed()}, ["repo_path", "confirmed"]),
    tool("sam_git_stage", "Stage only explicitly named files; credential and private-key files are blocked. Requires confirmed=true.", {"repo_path": schema_string(), "paths": {"type": "array", "items": schema_string(), "minItems": 1, "maxItems": 100}, "confirmed": schema_confirmed()}, ["repo_path", "paths", "confirmed"]),
    tool("sam_git_commit", "Commit only the already-staged set after secret-path checks. Requires confirmed=true.", {"repo_path": schema_string(), "message": schema_string(), "confirmed": schema_confirmed()}, ["repo_path", "message", "confirmed"]),
    tool("sam_git_push", "Push a named/current branch to origin without force; remote rules still apply. Requires confirmed=true.", {"repo_path": schema_string(), "branch": schema_string(), "confirmed": schema_confirmed()}, ["repo_path", "confirmed"]),
    tool("sam_read_file", "Read UTF-8 repository files, excluding secrets and .git internals.", {"repo_path": schema_string(), "path": schema_string(), "max_chars": {"type": "integer"}}, ["repo_path", "path"]),
    tool("sam_write_file", "Atomically write a UTF-8 repository file. Requires confirmed=true; secret paths are blocked.", {"repo_path": schema_string(), "path": schema_string(), "content": schema_string(), "confirmed": schema_confirmed()}, ["repo_path", "path", "content", "confirmed"]),
    tool("sam_actuator_status", "Read the local SAM Actuator status JSON.", {"repo_path": schema_string()}),
]

HANDLERS: dict[str, Callable[[dict[str, Any]], dict[str, Any]]] = {
    "sam_workspace_list": workspace_list, "sam_git_status": git_status, "sam_git_branches": git_branches,
    "sam_git_log": git_log, "sam_git_fetch": git_fetch, "sam_git_diff": git_diff,
    "sam_git_branch_create": git_branch_create, "sam_git_pull_ff_only": git_pull,
    "sam_git_stage": git_stage, "sam_git_commit": git_commit, "sam_git_push": git_push,
    "sam_read_file": read_file, "sam_write_file": write_file, "sam_actuator_status": actuator_status,
}


def handle_message(message: dict[str, Any]) -> dict[str, Any] | None:
    method, request_id = message.get("method"), message.get("id")
    if isinstance(method, str) and method.startswith("notifications/"):
        return None
    if method == "initialize":
        params = message.get("params", {})
        version = params.get("protocolVersion") if isinstance(params, dict) else None
        return {"jsonrpc": "2.0", "id": request_id, "result": {
            "protocolVersion": version if version in {"2025-11-25", "2025-06-18", "2024-11-05"} else PROTOCOL_VERSION,
            "capabilities": {"tools": {"listChanged": False}},
            "serverInfo": {"name": SERVER_NAME, "version": "1.0.0"}}}
    if method == "ping":
        return {"jsonrpc": "2.0", "id": request_id, "result": {}}
    if method == "tools/list":
        return {"jsonrpc": "2.0", "id": request_id, "result": {"tools": TOOLS}}
    if method == "tools/call":
        params = message.get("params", {})
        if not isinstance(params, dict) or params.get("name") not in HANDLERS or not isinstance(params.get("arguments", {}), dict):
            return {"jsonrpc": "2.0", "id": request_id, "error": {"code": -32602, "message": "unknown tool or invalid arguments"}}
        try:
            result = HANDLERS[params["name"]](params.get("arguments", {}))
            return {"jsonrpc": "2.0", "id": request_id, "result": {"content": [{"type": "text", "text": json.dumps(result, ensure_ascii=False)}], "isError": False}}
        except Exception as exc:
            return {"jsonrpc": "2.0", "id": request_id, "result": {"content": [{"type": "text", "text": f"{type(exc).__name__}: {exc}"}], "isError": True}}
    if request_id is None:
        return None
    return {"jsonrpc": "2.0", "id": request_id, "error": {"code": -32601, "message": f"method not found: {method}"}}


def main() -> int:
    for raw in sys.stdin:
        try:
            message = json.loads(raw)
            response = handle_message(message) if isinstance(message, dict) and message.get("jsonrpc") == "2.0" else {
                "jsonrpc": "2.0", "id": None, "error": {"code": -32600, "message": "invalid JSON-RPC message"}}
        except json.JSONDecodeError as exc:
            response = {"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": str(exc)}}
        except Exception as exc:
            response = {"jsonrpc": "2.0", "id": None, "error": {"code": -32603, "message": str(exc)}}
        if response is not None:
            sys.stdout.write(json.dumps(response, ensure_ascii=False, separators=(",", ":")) + "\n")
            sys.stdout.flush()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
