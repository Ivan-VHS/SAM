"""Repository structure, Python import graph and change-hotspot analysis."""

from __future__ import annotations

import ast
from collections import Counter
from pathlib import Path
from typing import Any

from .common import WorkbenchError, git, repo_root, tracked_paths, should_skip_path, resolve_repo_file

LANGUAGES = {
    ".py": "Python", ".pyi": "Python", ".ts": "TypeScript", ".tsx": "TypeScript",
    ".js": "JavaScript", ".mjs": "JavaScript", ".jsx": "JavaScript",
    ".go": "Go", ".rs": "Rust", ".c": "C", ".h": "C/C++",
    ".cpp": "C++", ".hpp": "C++", ".cs": "C#", ".java": "Java",
    ".kt": "Kotlin", ".swift": "Swift", ".php": "PHP", ".rb": "Ruby",
    ".sh": "Shell", ".bash": "Shell", ".lua": "Lua", ".sql": "SQL",
    ".rpr": "Reaper", ".md": "Markdown", ".json": "JSON", ".yml": "YAML",
    ".yaml": "YAML", ".toml": "TOML", ".xml": "XML",
}


def _python_module(path: str) -> str | None:
    item = Path(path)
    if item.suffix != ".py":
        return None
    parts = list(item.with_suffix("").parts)
    if parts and parts[-1] == "__init__":
        parts.pop()
    if not parts or any(not part.isidentifier() for part in parts):
        return None
    return ".".join(parts)


def _python_edges(repo: Path, paths: list[str]) -> tuple[dict[str, list[str]], list[dict[str, str]]]:
    modules = {module: path for path in paths if (module := _python_module(path))}
    edges: dict[str, list[str]] = {name: [] for name in modules}
    parse_errors: list[dict[str, str]] = []
    for module, relative in modules.items():
        try:
            source = resolve_repo_file(repo, relative).read_text(encoding="utf-8")
            tree = ast.parse(source, filename=relative)
        except (OSError, UnicodeDecodeError, SyntaxError, WorkbenchError) as exc:
            parse_errors.append({"path": relative, "detail": str(exc)})
            continue
        found: set[str] = set()
        for node in ast.walk(tree):
            candidates: list[str] = []
            if isinstance(node, ast.Import):
                candidates.extend(alias.name for alias in node.names)
            elif isinstance(node, ast.ImportFrom) and node.module:
                candidates.append(node.module)
            for candidate in candidates:
                parts = candidate.split(".")
                while parts:
                    target = ".".join(parts)
                    if target in modules and target != module:
                        found.add(target)
                        break
                    parts.pop()
        edges[module] = sorted(found)
    return edges, parse_errors


def _find_cycles(edges: dict[str, list[str]], limit: int = 100) -> list[list[str]]:
    state: dict[str, int] = {}
    stack: list[str] = []
    found: set[tuple[str, ...]] = set()

    def visit(node: str) -> None:
        if len(found) >= limit:
            return
        state[node] = 1
        stack.append(node)
        for target in edges.get(node, []):
            if state.get(target, 0) == 0:
                visit(target)
            elif state.get(target) == 1:
                start = stack.index(target)
                cycle = stack[start:] + [target]
                body = cycle[:-1]
                rotations = [tuple(body[index:] + body[:index]) for index in range(len(body))]
                canonical = min(rotations) if rotations else tuple(body)
                found.add(canonical)
        stack.pop()
        state[node] = 2

    for node in sorted(edges):
        if state.get(node, 0) == 0:
            visit(node)
    return [list(item) + [item[0]] for item in sorted(found)]


def analyze_repository(repo: str | Path) -> dict[str, Any]:
    root = repo_root(repo)
    paths = [item for item in tracked_paths(root) if not should_skip_path(item)]
    language_counts: Counter[str] = Counter()
    top_level: Counter[str] = Counter()
    biggest: list[dict[str, Any]] = []
    for relative in paths:
        item = Path(relative)
        language_counts[LANGUAGES.get(item.suffix.lower(), "Other")] += 1
        top_level[item.parts[0] if len(item.parts) > 1 else "<root>"] += 1
        try:
            absolute = resolve_repo_file(root, relative)
            size = absolute.stat().st_size
        except (OSError, WorkbenchError):
            continue
        if size:
            biggest.append({"path": relative, "bytes": size})
    biggest.sort(key=lambda item: (-item["bytes"], item["path"]))

    edges, parse_errors = _python_edges(root, paths)
    cycles = _find_cycles(edges)
    changed = git(root, "log", "-n", "100", "--format=", "--name-only")
    touches = Counter(line.strip() for line in changed.splitlines() if line.strip())
    hotspots = [
        {"path": path, "recent_commits": count}
        for path, count in touches.most_common(20)
    ]
    return {
        "schema": "sam.workbench.repository-archaeology.v1",
        "repository": str(root),
        "tracked_file_count": len(paths),
        "language_counts": dict(sorted(language_counts.items(), key=lambda row: (-row[1], row[0]))),
        "top_level_domains": [
            {"path": path, "files": count}
            for path, count in sorted(top_level.items(), key=lambda row: (-row[1], row[0]))
        ],
        "largest_files": biggest[:20],
        "python_module_count": len(edges),
        "python_import_edges": sum(len(value) for value in edges.values()),
        "python_import_cycles": cycles,
        "python_parse_errors": parse_errors[:50],
        "recent_change_hotspots": hotspots,
        "analysis_boundary": "heuristic source inventory; not a proof of dead code or semantic dependency completeness",
    }
