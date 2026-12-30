#!/usr/bin/env python3
"""SAM control-plane CLI for repository workflow contracts and safe fleet automation."""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

VERSION = "1.2.0"
ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


def is_full_commit_sha(value: str) -> bool:
    """Return whether value is a complete SHA-1 or SHA-256 object id."""
    return (
        isinstance(value, str)
        and len(value) in (40, 64)
        and all(character in "0123456789abcdef" for character in value)
    )


DEFAULT_CONFIG = ROOT / ".github" / "federation-repos.json"
DEFAULT_POLICY = ROOT / ".github" / "auto-merge-omega-policy.v1.json"


def load_json(path: Path) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError) as exc:
        raise ValueError(f"cannot read valid UTF-8 JSON from {path}: {exc}") from exc
    except json.JSONDecodeError as exc:
        raise ValueError(f"invalid JSON in {path}:{exc.lineno}:{exc.colno}: {exc.msg}") from exc


def load_yaml(path: Path) -> Any:
    try:
        import yaml
    except ImportError as exc:
        raise RuntimeError(
            "PyYAML is required for workflow validation. Install it with: "
            "python -m pip install PyYAML==6.0.2"
        ) from exc

    try:
        return yaml.load(path.read_text(encoding="utf-8"), Loader=yaml.BaseLoader)
    except (OSError, UnicodeError, yaml.YAMLError) as exc:
        raise ValueError(f"invalid UTF-8 workflow YAML in {path}: {exc}") from exc


def inspect_repository(repo: Path) -> dict[str, Any]:
    repo = repo.resolve()
    workflow_dir = repo / ".github" / "workflows"
    errors: list[str] = []
    warnings: list[str] = []
    workflows: list[dict[str, Any]] = []

    if not repo.is_dir():
        return {"repository": str(repo), "errors": [f"repository path does not exist: {repo}"],
                "warnings": [], "workflows": []}

    if not workflow_dir.is_dir():
        errors.append("missing .github/workflows directory")
        return {"repository": str(repo), "errors": errors, "warnings": warnings,
                "workflows": workflows}

    files = sorted([*workflow_dir.rglob("*.yml"), *workflow_dir.rglob("*.yaml")])
    if not files:
        errors.append("no GitHub Actions workflow files found")

    gate_path = workflow_dir / "sam-ecosystem.yml"
    if not gate_path.is_file():
        errors.append("missing required SAM control-plane entrypoint: .github/workflows/sam-ecosystem.yml")

    for path in files:
        relative = path.relative_to(repo).as_posix()
        try:
            document = load_yaml(path)
        except (ValueError, RuntimeError) as exc:
            errors.append(str(exc))
            continue

        if not isinstance(document, dict):
            errors.append(f"{relative}: workflow root must be a YAML mapping")
            continue

        if not isinstance(document.get("name"), str) or not document.get("name", "").strip():
            errors.append(f"{relative}: missing non-empty workflow name")
        if "on" not in document:
            errors.append(f"{relative}: missing trigger declaration ('on')")
        if not isinstance(document.get("jobs"), dict) or not document.get("jobs"):
            errors.append(f"{relative}: jobs must be a non-empty mapping")
            continue

        workflow_warnings: list[str] = []
        if "permissions" not in document and not any(
            isinstance(job, dict) and "permissions" in job
            for job in document["jobs"].values()
        ):
            workflow_warnings.append("no explicit permissions block")
        if "concurrency" not in document:
            workflow_warnings.append("no workflow-level concurrency group")

        for job_id, job in document["jobs"].items():
            if not isinstance(job, dict):
                errors.append(f"{relative}: job '{job_id}' must be a mapping")
                continue
            if "runs-on" not in job and "uses" not in job:
                errors.append(f"{relative}: job '{job_id}' needs runs-on or reusable-workflow uses")
            if "timeout-minutes" not in job:
                workflow_warnings.append(f"job '{job_id}' has no timeout-minutes")

        def collect_uses(value: Any) -> list[str]:
            found: list[str] = []
            if isinstance(value, dict):
                for key, child in value.items():
                    if key == "uses" and isinstance(child, str):
                        found.append(child)
                    else:
                        found.extend(collect_uses(child))
            elif isinstance(value, list):
                for child in value:
                    found.extend(collect_uses(child))
            return found

        for action_ref in collect_uses(document):
            if action_ref.startswith("./") or action_ref.startswith("docker://"):
                continue
            if "@" not in action_ref:
                workflow_warnings.append(f"uses reference has no version pin: {action_ref}")
                continue
            revision = action_ref.rsplit("@", 1)[1]
            if not is_full_commit_sha(revision):
                workflow_warnings.append(f"action/reusable workflow is not pinned to a full SHA-1/SHA-256 commit: {action_ref}")

        trigger_text = json.dumps(document.get("on", {}), ensure_ascii=False)
        if "pull_request_target" in trigger_text:
            if "run" in json.dumps(document.get("jobs", {}), ensure_ascii=False):
                workflow_warnings.append(
                    "pull_request_target workflow contains run steps; verify that untrusted PR code is never executed"
                )

        workflows.append({
            "path": relative,
            "name": document.get("name", ""),
            "jobs": len(document["jobs"]),
            "warnings": workflow_warnings,
        })
        warnings.extend(f"{relative}: {warning}" for warning in workflow_warnings)

    return {
        "repository": str(repo),
        "workflow_count": len(workflows),
        "error_count": len(errors),
        "warning_count": len(warnings),
        "errors": errors,
        "warnings": warnings,
        "workflows": workflows,
    }


def print_report(report: dict[str, Any], output_format: str) -> None:
    if output_format == "json":
        print(json.dumps(report, ensure_ascii=False, indent=2))
        return

    print(f"SAM Control Plane {VERSION}")
    print(f"Repository: {report['repository']}")
    print(
        f"Workflows: {report.get('workflow_count', 0)} | "
        f"Errors: {report['error_count']} | Warnings: {report['warning_count']}"
    )
    for error in report["errors"]:
        print(f"ERROR  {error}")
    for warning in report["warnings"]:
        print(f"WARN   {warning}")
    if not report["errors"]:
        print("RESULT: PASS — workflow contract is structurally valid.")
    else:
        print("RESULT: FAIL — fix the errors before merging.")


def command_verify(args: argparse.Namespace) -> int:
    report = inspect_repository(Path(args.repo))
    print_report(report, args.format)
    return 1 if report["error_count"] else 0


def command_fleet_list(args: argparse.Namespace) -> int:
    try:
        config = load_json(Path(args.config))
    except ValueError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2

    repositories = config.get("repositories") if isinstance(config, dict) else None
    if not isinstance(repositories, list):
        print("ERROR: federation config must contain a repositories array", file=sys.stderr)
        return 2

    print(f"Fleet config: {args.config}")
    for item in repositories:
        if not isinstance(item, dict):
            continue
        state = "enabled" if item.get("enabled") is True else "disabled"
        branches = ", ".join(item.get("base_branches", ["main"]))
        print(f"{state:8} {item.get('repo', '<invalid>')}  [{branches}]")
    return 0



def command_fleet_audit(args: argparse.Namespace) -> int:
    script = ROOT / "tools" / "ecosystem_audit.py"
    command = [
        sys.executable,
        str(script),
        "--config", str(Path(args.config).resolve()),
        "--repos-root", str(Path(args.repos_root).resolve()),
        "--stale-days", str(args.stale_days),
        "--large-object-mib", str(args.large_object_mib),
        "--format", args.format,
    ]
    if args.output:
        command.extend(["--output", str(Path(args.output).resolve())])
    try:
        return subprocess.run(command, cwd=ROOT, check=False).returncode
    except OSError as exc:
        print(f"ERROR: cannot start fleet audit: {exc}", file=sys.stderr)
        return 2

def command_fleet_run(args: argparse.Namespace) -> int:
    if args.mode == "request" and not args.confirm:
        print(
            "Refusing to request auto-merge without explicit --confirm. "
            "Use 'fleet dry-run' first.",
            file=sys.stderr,
        )
        return 2

    script = ROOT / "scripts" / "fleet_automerge.sh"
    if not script.is_file():
        print(f"ERROR: fleet adapter not found: {script}", file=sys.stderr)
        return 2

    environment = os.environ.copy()
    environment["DRY_RUN"] = "1" if args.mode == "dry-run" else "0"
    try:
        return subprocess.run(
            ["bash", str(script), str(Path(args.config).resolve())],
            cwd=ROOT,
            env=environment,
            check=False,
        ).returncode
    except FileNotFoundError:
        print("ERROR: Bash is required for fleet automation (Git Bash or WSL on Windows).",
              file=sys.stderr)
        return 2


def command_doctor(args: argparse.Namespace) -> int:
    repo = Path(args.repo).resolve()
    checks = {
        "git": shutil.which("git") is not None,
        "gh": shutil.which("gh") is not None,
        "jq": shutil.which("jq") is not None,
    }
    try:
        import yaml  # noqa: F401
        checks["PyYAML"] = True
    except ImportError:
        checks["PyYAML"] = False

    checks["workflow directory"] = (repo / ".github" / "workflows").is_dir()
    checks["SAM control-plane entrypoint"] = (
        repo / ".github" / "workflows" / "sam-ecosystem.yml"
    ).is_file()

    for name, available in checks.items():
        print(f"{'OK' if available else 'MISSING':7} {name}")

    if checks["gh"] and checks["jq"]:
        auth = subprocess.run(
            ["gh", "auth", "status"], stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL, check=False,
        )
        print(f"{'OK' if auth.returncode == 0 else 'MISSING':7} GitHub CLI authentication")
    return 0 if all(checks.values()) else 1



def command_language(args: argparse.Namespace) -> int:
    from sam import reaper
    if args.language_action == "info":
        print(f"Reference runtime: {reaper.REPOSITORY}@{reaper.PIN}")
        print("Install target: .sam-runtime/reaper (isolated virtual environment)")
        print("SAM consumes the pinned upstream reference runtime; it does not bundle a self-hosted compiler.")
        return 0
    if args.language_action == "install":
        return reaper.install(ROOT)
    if args.language_action == "verify":
        return reaper.verify(ROOT)
    if args.language_action == "uninstall":
        return reaper.uninstall(ROOT, getattr(args, "confirm", None))
    return 2


def command_integration(args: argparse.Namespace) -> int:
    from sam.sil import compile_file
    try:
        artifact = compile_file(Path(args.source), ROOT)
    except (OSError, ValueError) as exc:
        print(f"SIL ERROR: {exc}", file=sys.stderr)
        return 1
    if args.integration_action == "validate":
        print(f"SIL 1 PASS: {len(artifact['integrations'])} integrations; source sha256 {artifact['source_sha256']}")
        for item in artifact["integrations"]:
            print(f"{item['id']:12} {item['adapter']:14} {item['direction']:5} timeout={item['timeout_ms']}ms")
        return 0
    print(json.dumps(artifact, ensure_ascii=False, indent=2))
    return 0


def command_admin_validate(args: argparse.Namespace) -> int:
    from sam.admin import validate_registry
    report = validate_registry(ROOT)
    if args.format == "json":
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print(f"Managed registry: {'PASS' if report['valid'] else 'FAIL'} | checks={report['checks']} | cli={report['cli_tools']} | audit={report['audit_events']}")
        for error in report["errors"]:
            print(f"ERROR {error}")
    return 0 if report["valid"] else 1


def command_admin_list(args: argparse.Namespace) -> int:
    from sam.admin import list_resources
    collection = "cli_tools" if args.collection == "cli" else "checks"
    try:
        items = list_resources(ROOT, collection)
    except ValueError as exc:
        print(f"ADMIN ERROR: {exc}", file=sys.stderr)
        return 1
    for item in items:
        reference = item["workflow" if collection == "checks" else "entry"]
        print(f"{item['state']:8} {item['id']:24} {reference}")
    return 0


def command_admin_retire(args: argparse.Namespace) -> int:
    from sam.admin import retire_resource
    collection = "cli_tools" if args.collection == "cli" else "checks"
    try:
        result = retire_resource(ROOT, collection, args.identifier, args.reason,
                                 apply=args.apply, confirmation=args.confirm)
    except ValueError as exc:
        print(f"ADMIN ERROR: {exc}", file=sys.stderr)
        return 1
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


def command_admin_cleanup(args: argparse.Namespace) -> int:
    from sam.admin import cleanup_generated
    try:
        result = cleanup_generated(ROOT, apply=args.apply, confirmation=args.confirm)
    except ValueError as exc:
        print(f"ADMIN ERROR: {exc}", file=sys.stderr)
        return 1
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="samctl",
        description="One CLI for SAM workflow contracts and safe GitHub fleet automation.",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {VERSION}")
    commands = parser.add_subparsers(dest="command", required=True)

    for name, handler in (("verify", command_verify), ("audit", command_verify)):
        item = commands.add_parser(name, help="validate workflow structure and report policy drift")
        item.add_argument("--repo", default=".", help="repository working tree (default: current directory)")
        item.add_argument("--format", choices=("text", "json"), default="text")
        item.set_defaults(handler=handler)

    fleet = commands.add_parser("fleet", help="inspect and operate the configured repository fleet")
    fleet_commands = fleet.add_subparsers(dest="fleet_command", required=True)
    listing = fleet_commands.add_parser("list", help="list configured repositories")
    listing.add_argument("--config", default=str(DEFAULT_CONFIG))
    listing.set_defaults(handler=command_fleet_list)

    audit = fleet_commands.add_parser(
        "audit", help="measure local Git, LFS, branch, and workflow hygiene"
    )
    audit.add_argument("--config", default=str(DEFAULT_CONFIG))
    audit.add_argument(
        "--repos-root", default=str(ROOT.parent),
        help="directory containing one local clone per repository name"
    )
    audit.add_argument("--stale-days", type=int, default=90)
    audit.add_argument("--large-object-mib", type=int, default=10)
    audit.add_argument(
        "--format", choices=("text", "json", "markdown"), default="text"
    )
    audit.add_argument("--output", help="optional output file")
    audit.set_defaults(handler=command_fleet_audit)

    for mode, help_text in (
        ("dry-run", "evaluate auto-merge eligibility without side effects"),
        ("request", "request GitHub auto-merge for explicitly opted-in eligible PRs"),
    ):
        item = fleet_commands.add_parser(mode, help=help_text)
        item.add_argument("--config", default=str(DEFAULT_CONFIG))
        item.add_argument("--confirm", action="store_true",
                          help="required acknowledgement for the request mode")
        item.set_defaults(handler=command_fleet_run, mode=mode)


    language = commands.add_parser("language", help="manage the pinned Reaper language runtime")
    language_commands = language.add_subparsers(dest="language_action", required=True)
    for action in ("info", "install", "verify", "uninstall"):
        item = language_commands.add_parser(action)
        if action == "uninstall":
            item.add_argument("--confirm")
        item.set_defaults(handler=command_language)

    integration = commands.add_parser("integration", help="validate or compile SAM Integration Language")
    integration_commands = integration.add_subparsers(dest="integration_action", required=True)
    for action in ("validate", "compile"):
        item = integration_commands.add_parser(action)
        item.add_argument("--source", default="integrations/sam.sil")
        item.set_defaults(handler=command_integration)

    admin = commands.add_parser("admin", help="manage SAM-owned registries and generated artifacts")
    admin_commands = admin.add_subparsers(dest="admin_action", required=True)
    validate = admin_commands.add_parser("validate")
    validate.add_argument("--format", choices=("text", "json"), default="text")
    validate.set_defaults(handler=command_admin_validate)
    for name in ("checks", "cli"):
        group = admin_commands.add_parser(name, help=f"inspect and retire SAM-owned {name} registry entries")
        group_commands = group.add_subparsers(dest="registry_action", required=True)
        show = group_commands.add_parser("list")
        show.set_defaults(handler=command_admin_list, collection=name)
        retire = group_commands.add_parser("retire")
        retire.add_argument("identifier")
        retire.add_argument("--reason", required=True)
        retire.add_argument("--apply", action="store_true", help="write the retirement record; default is dry-run")
        retire.add_argument("--confirm", help="must exactly match the target entry id")
        retire.set_defaults(handler=command_admin_retire, collection=name)
    cleanup = admin_commands.add_parser("cleanup", help="preview or remove allow-listed generated artifacts")
    cleanup.add_argument("--apply", action="store_true", help="remove files; default is dry-run")
    cleanup.add_argument("--confirm", help="must be CLEAN-SAM when --apply is used")
    cleanup.set_defaults(handler=command_admin_cleanup)

    doctor = commands.add_parser("doctor", help="check local tooling and repository setup")
    doctor.add_argument("--repo", default=".")
    doctor.set_defaults(handler=command_doctor)
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return int(args.handler(args))
    except (ValueError, RuntimeError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
