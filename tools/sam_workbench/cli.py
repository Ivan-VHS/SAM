"""Command-line entry point for SAM GitHub Workbench."""

from __future__ import annotations

import argparse
import sys
from typing import Any

from . import __version__
from .common import WorkbenchError, json_text
from .dependency_lab import analyze_dependencies
from .git_blob_manager import compare_blobs, create_blob, export_blob, inspect_blob, list_blobs, verify_blob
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
        description="SAM's PR, dependency, architecture, security, release, file and Git-object tools.",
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

    showing = actions.add_parser("show", help="preview one tracked text file")
    showing.add_argument("--repo", default=".")
    showing.add_argument("--path", required=True)
    showing.add_argument("--include-sensitive", action="store_true")
    showing.add_argument("--raw", action="store_true", help="disable display redaction")
    showing.add_argument("--format", choices=("text", "json"), default="text")

    blob_commands = commands.add_parser(
        "blob", help="inspect and manage binary-safe Git blob objects in a local clone"
    )
    blob_actions = blob_commands.add_subparsers(dest="blob_command", required=True)

    blob_listing = blob_actions.add_parser("list", help="list blob objects reachable from a Git tree")
    blob_listing.add_argument("--repo", default=".")
    blob_listing.add_argument("--revision", default="HEAD")
    blob_listing.add_argument("--prefix", default="")
    blob_listing.add_argument("--limit", type=int, default=200)
    blob_listing.add_argument("--include-sensitive", action="store_true")
    blob_listing.add_argument("--format", choices=("text", "json"), default="text")

    blob_info = blob_actions.add_parser("info", help="inspect an existing blob by full object ID")
    blob_info.add_argument("--repo", default=".")
    blob_info.add_argument("--sha", required=True)
    blob_info.add_argument("--format", choices=("text", "json"), default="text")

    blob_create = blob_actions.add_parser("create", help="write raw file bytes as a local Git blob object")
    blob_create.add_argument("--repo", default=".")
    blob_create.add_argument("--file", required=True)
    blob_create.add_argument("--include-sensitive", action="store_true")
    blob_create.add_argument("--format", choices=("text", "json"), default="text")

    blob_export = blob_actions.add_parser("export", help="export a blob's exact bytes to a file")
    blob_export.add_argument("--repo", default=".")
    blob_export.add_argument("--sha", required=True)
    blob_export.add_argument("--output", required=True)
    blob_export.add_argument("--force", action="store_true", help="replace an existing destination")
    blob_export.add_argument("--format", choices=("text", "json"), default="text")

    blob_verify = blob_actions.add_parser("verify", help="verify a file against a blob object ID")
    blob_verify.add_argument("--repo", default=".")
    blob_verify.add_argument("--sha", required=True)
    blob_verify.add_argument("--file", required=True)
    blob_verify.add_argument("--include-sensitive", action="store_true")
    blob_verify.add_argument("--format", choices=("text", "json"), default="text")

    blob_compare = blob_actions.add_parser("compare", help="compare two blobs byte-for-byte")
    blob_compare.add_argument("--repo", default=".")
    blob_compare.add_argument("--left", required=True)
    blob_compare.add_argument("--right", required=True)
    blob_compare.add_argument("--format", choices=("text", "json"), default="text")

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
        elif args.command == "blob":
            exit_code = 0
            if args.blob_command == "list":
                report = list_blobs(
                    args.repo, revision=args.revision, prefix=args.prefix,
                    limit=args.limit, include_sensitive=args.include_sensitive,
                )
            elif args.blob_command == "info":
                report = inspect_blob(args.repo, args.sha)
            elif args.blob_command == "create":
                report = create_blob(
                    args.repo, args.file, include_sensitive=args.include_sensitive,
                )
            elif args.blob_command == "export":
                report = export_blob(args.repo, args.sha, args.output, overwrite=args.force)
            elif args.blob_command == "verify":
                report = verify_blob(
                    args.repo, args.sha, args.file,
                    include_sensitive=args.include_sensitive,
                )
                if not report["matches"]:
                    exit_code = 1
            else:
                report = compare_blobs(args.repo, args.left, args.right)
                if not report["same_content"]:
                    exit_code = 1
            _print(report, args.format)
            return exit_code
        else:
            raise WorkbenchError("unknown Workbench command")
        _print(report, args.format)
        return 0
    except (WorkbenchError, OSError, ValueError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
