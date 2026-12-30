"""Command-line entry point for SAM GitHub Workbench."""

from __future__ import annotations

import argparse
import sys
from typing import Any

from . import __version__
from .common import WorkbenchError, json_text
from .dependency_lab import analyze_dependencies
from .github_file_manager import list_files, search_files, show_file
from .pr_intelligence import analyze_pull_request
from .release_train import build_release_plan
from .repository_archaeology import analyze_repository
from .security_radar import scan_repository


def _print(value: Any, output_format: str) -> None:
    if output_format == "json":
        print(json_text(value))
        return
    if isinstance(value, dict):
        print(f"SAM GitHub Workbench {__version__}")
        print(f"Operation: {value.get('operation', value.get('schema', 'report'))}")
        for key, item in value.items():
            if key in {"schema", "repository", "workspace", "manifest", "execution", "read_only"}:
                continue
            if isinstance(item, list):
                print(f"{key}: {len(item)} item(s)")
            elif isinstance(item, dict):
                print(f"{key}: {len(item)} field(s)")
            else:
                print(f"{key}: {item}")
        return
    print(value)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="sam-workbench",
        description="SAM's read-only PR, dependency, architecture, security, release and file intelligence tools.",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    commands = parser.add_subparsers(dest="command", required=True)

    pr = commands.add_parser("pr", help="analyze a GitHub pull request using gh CLI")
    pr.add_argument("--repo", default=".")
    pr.add_argument("--number", type=int, required=True)
    pr.add_argument("--format", choices=("text", "json"), default="text")

    dependencies = commands.add_parser("dependencies", help="inspect manifests, lockfiles and version bounds")
    dependencies.add_argument("--repo", default=".")
    dependencies.add_argument("--format", choices=("text", "json"), default="text")

    archaeology = commands.add_parser("archaeology", help="map files, languages, Python imports and change hotspots")
    archaeology.add_argument("--repo", default=".")
    archaeology.add_argument("--format", choices=("text", "json"), default="text")

    security = commands.add_parser("security", help="scan tracked files for secrets and unsafe patterns")
    security.add_argument("--repo", default=".")
    security.add_argument("--include-untracked", action="store_true")
    security.add_argument("--strict", action="store_true", help="exit 1 when findings are present")
    security.add_argument("--format", choices=("text", "json"), default="text")

    release = commands.add_parser("release-train", help="validate and order a multi-repository release manifest")
    release.add_argument("--workspace", default=".")
    release.add_argument("--manifest", required=True)
    release.add_argument("--format", choices=("text", "json"), default="text")

    file_commands = commands.add_parser("files", help="list, search or preview files from a local GitHub clone")
    actions = file_commands.add_subparsers(dest="file_command", required=True)
    listing = actions.add_parser("list", help="list tracked files")
    listing.add_argument("--repo", default=".")
    listing.add_argument("--prefix", default="")
    listing.add_argument("--limit", type=int, default=200)
    listing.add_argument("--include-sensitive", action="store_true")
    listing.add_argument("--format", choices=("text", "json"), default="text")

    searching = actions.add_parser("search", help="search tracked text files")
    searching.add_argument("--repo", default=".")
    searching.add_argument("--query", required=True)
    searching.add_argument("--glob", default="*")
    searching.add_argument("--limit", type=int, default=100)
    searching.add_argument("--include-sensitive", action="store_true")
    searching.add_argument("--format", choices=("text", "json"), default="text")

    showing = actions.add_parser("show", help="preview one tracked file")
    showing.add_argument("--repo", default=".")
    showing.add_argument("--path", required=True)
    showing.add_argument("--include-sensitive", action="store_true")
    showing.add_argument("--raw", action="store_true", help="disable display redaction")
    showing.add_argument("--format", choices=("text", "json"), default="text")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        if args.command == "pr":
            report = analyze_pull_request(args.repo, args.number)
        elif args.command == "dependencies":
            report = analyze_dependencies(args.repo)
        elif args.command == "archaeology":
            report = analyze_repository(args.repo)
        elif args.command == "security":
            report = scan_repository(args.repo, include_untracked=args.include_untracked)
            if args.strict and report["finding_count"]:
                _print(report, args.format)
                return 1
        elif args.command == "release-train":
            report = build_release_plan(args.manifest, args.workspace)
        elif args.command == "files":
            if args.file_command == "list":
                report = list_files(
                    args.repo, prefix=args.prefix, limit=args.limit,
                    include_sensitive=args.include_sensitive,
                )
            elif args.file_command == "search":
                report = search_files(
                    args.repo, args.query, glob=args.glob, limit=args.limit,
                    include_sensitive=args.include_sensitive,
                )
            else:
                report = show_file(
                    args.repo, args.path,
                    allow_sensitive=args.include_sensitive, raw=args.raw,
                )
        else:
            raise WorkbenchError("unknown Workbench command")
        _print(report, args.format)
        return 0
    except (WorkbenchError, OSError, ValueError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
