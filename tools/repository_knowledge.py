#!/usr/bin/env python3
"""Local knowledge-map validator and search utility for this repository."""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path, PurePosixPath

try:
    import tomllib
except ModuleNotFoundError:
    try:
        import tomli as tomllib  # type: ignore[no-redef]
    except ModuleNotFoundError:
        tomllib = None  # type: ignore[assignment]

ROOT = Path(__file__).resolve().parents[1]
KNOWLEDGE = ROOT / ".knowledge"
GRAPH_FILE = KNOWLEDGE / "graph.json"
CURRICULUM_FILE = KNOWLEDGE / "curriculum.yaml"
GLOSSARY_FILE = KNOWLEDGE / "glossary.toml"
IGNORED_DIRS = {".git", ".venv", "build", "dist", "site", "node_modules", "__pycache__"}


class KnowledgeError(Exception):
    """Raised when the local knowledge contract is inconsistent."""


def safe_file(raw: object, label: str) -> Path:
    if not isinstance(raw, str) or not raw.strip():
        raise KnowledgeError(f"{label}: expected a non-empty relative path")
    rel = PurePosixPath(raw)
    if rel.is_absolute() or ".." in rel.parts:
        raise KnowledgeError(f"{label}: path must stay inside the repository: {raw}")
    target = (ROOT / Path(*rel.parts)).resolve()
    try:
        target.relative_to(ROOT.resolve())
    except ValueError as exc:
        raise KnowledgeError(f"{label}: path escapes the repository: {raw}") from exc
    return target


def read_json(path: Path, label: str) -> dict:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise KnowledgeError(f"cannot read {label}: {exc}") from exc
    if not isinstance(value, dict):
        raise KnowledgeError(f"{label}: top-level value must be an object")
    return value


def load_contracts() -> tuple[dict, dict, dict]:
    graph = read_json(GRAPH_FILE, "knowledge graph")
    # JSON is a valid YAML 1.2 subset, so curriculum remains dependency-free.
    curriculum = read_json(CURRICULUM_FILE, "curriculum YAML")
    if tomllib is None:
        raise KnowledgeError("Python 3.11+ is required to read glossary.toml")
    try:
        glossary = tomllib.loads(GLOSSARY_FILE.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise KnowledgeError(f"cannot read glossary.toml: {exc}") from exc
    return graph, curriculum, glossary


def verify() -> int:
    try:
        graph, curriculum, glossary = load_contracts()
        if graph.get("schema_version") != 1:
            raise KnowledgeError("graph schema_version must equal 1")
        nodes = graph.get("nodes")
        edges = graph.get("edges")
        if not isinstance(nodes, list) or not nodes:
            raise KnowledgeError("graph.nodes must be a non-empty array")
        if not isinstance(edges, list):
            raise KnowledgeError("graph.edges must be an array")

        by_id: dict[str, dict] = {}
        for node in nodes:
            if not isinstance(node, dict):
                raise KnowledgeError("every graph node must be an object")
            node_id = node.get("id")
            title = node.get("title")
            if not isinstance(node_id, str) or not node_id.strip():
                raise KnowledgeError("every node needs a non-empty id")
            if node_id in by_id:
                raise KnowledgeError(f"duplicate graph node id: {node_id}")
            if not isinstance(title, str) or not title.strip():
                raise KnowledgeError(f"{node_id}: title is required")
            path = safe_file(node.get("path"), f"node {node_id}")
            if not path.is_file():
                raise KnowledgeError(f"{node_id}: document not found: {node.get('path')}")
            by_id[node_id] = node

        for edge in edges:
            if not isinstance(edge, dict):
                raise KnowledgeError("every graph edge must be an object")
            source, target = edge.get("from"), edge.get("to")
            relation = edge.get("relation")
            if source not in by_id or target not in by_id:
                raise KnowledgeError(f"edge references an unknown node: {source} -> {target}")
            if not isinstance(relation, str) or not relation.strip():
                raise KnowledgeError(f"edge {source} -> {target}: relation is required")

        if curriculum.get("schema_version") != 1:
            raise KnowledgeError("curriculum schema_version must equal 1")
        tracks = curriculum.get("tracks")
        if not isinstance(tracks, dict) or not tracks:
            raise KnowledgeError("curriculum.tracks must be a non-empty object")
        for track_id, track in tracks.items():
            if not isinstance(track, dict):
                raise KnowledgeError(f"curriculum track {track_id} must be an object")
            title = track.get("title")
            steps = track.get("steps")
            if not isinstance(title, str) or not title.strip():
                raise KnowledgeError(f"curriculum track {track_id}: title is required")
            if not isinstance(steps, list) or not steps:
                raise KnowledgeError(f"curriculum track {track_id}: steps are required")
            for step in steps:
                if step not in by_id:
                    raise KnowledgeError(f"curriculum track {track_id}: unknown node {step}")

        terms = glossary.get("terms")
        if not isinstance(terms, dict) or not terms:
            raise KnowledgeError("glossary.toml must define a non-empty [terms.*] table")
        for term_id, term in terms.items():
            if not isinstance(term, dict):
                raise KnowledgeError(f"glossary term {term_id} must be a table")
            for field in ("name", "definition"):
                value = term.get(field)
                if not isinstance(value, str) or not value.strip():
                    raise KnowledgeError(f"glossary term {term_id}: {field} is required")

        print(
            f"Knowledge map OK: {len(nodes)} documents, {len(edges)} relationships, "
            f"{len(tracks)} learning paths, {len(terms)} glossary terms."
        )
        return 0
    except KnowledgeError as exc:
        print(f"knowledge-map: FAIL — {exc}", file=sys.stderr)
        return 1


def markdown_sources() -> list[Path]:
    paths = list(ROOT.glob("*.md"))
    docs = ROOT / "docs"
    if docs.is_dir():
        for path in docs.rglob("*.md"):
            if not any(part in IGNORED_DIRS for part in path.parts):
                paths.append(path)
    return sorted({path.resolve() for path in paths if path.is_file()})


def search(query: str, limit: int) -> int:
    needle = query.casefold()
    matches = 0
    for path in markdown_sources():
        try:
            lines = path.read_text(encoding="utf-8").splitlines()
        except (OSError, UnicodeError):
            continue
        for line_number, line in enumerate(lines, start=1):
            if needle in line.casefold():
                relative = path.relative_to(ROOT).as_posix()
                print(f"{relative}:{line_number}: {line.strip()}")
                matches += 1
                if matches >= limit:
                    print(f"... stopped at {limit} matches")
                    return 0
    if matches == 0:
        print(f"No documentation matches for: {query}")
    else:
        print(f"{matches} documentation match(es).")
    return 0


def show_paths() -> int:
    try:
        _, curriculum, _ = load_contracts()
        graph, _, _ = load_contracts()
        titles = {node["id"]: node["title"] for node in graph["nodes"]}
        for track_id, track in curriculum["tracks"].items():
            print(f"\n{track['title']} ({track_id})")
            for index, node_id in enumerate(track["steps"], start=1):
                print(f"  {index}. {titles[node_id]}")
        return 0
    except (KnowledgeError, KeyError, TypeError) as exc:
        print(f"knowledge-map: FAIL — {exc}", file=sys.stderr)
        return 1


def show_map() -> int:
    try:
        graph, _, _ = load_contracts()
        for node in graph["nodes"]:
            print(f"{node['id']}: {node['title']} [{node['path']}]")
        for edge in graph["edges"]:
            print(f"  {edge['from']} --{edge['relation']}--> {edge['to']}")
        return 0
    except (KnowledgeError, KeyError, TypeError) as exc:
        print(f"knowledge-map: FAIL — {exc}", file=sys.stderr)
        return 1


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate and search the local project knowledge map.")
    subparsers = parser.add_subparsers(dest="command", required=True)
    subparsers.add_parser("verify", help="validate graph, learning paths and glossary")
    subparsers.add_parser("paths", help="list the available learning paths")
    subparsers.add_parser("map", help="print document nodes and relationships")
    search_parser = subparsers.add_parser("search", help="search local Markdown documentation")
    search_parser.add_argument("query")
    search_parser.add_argument("--limit", type=int, default=30)
    args = parser.parse_args()

    if args.command == "verify":
        return verify()
    if args.command == "paths":
        return show_paths()
    if args.command == "map":
        return show_map()
    if args.command == "search":
        if args.limit < 1:
            parser.error("--limit must be positive")
        return search(args.query, args.limit)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
