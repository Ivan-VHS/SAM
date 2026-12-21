#!/usr/bin/env python3
"""IVHS Repository Package Installer.

Selectively stages application bundles and builds declared CMake/Cargo/Python
targets. It does not launch installed applications and never invokes a shell.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
CATALOG = HERE / "catalog.json"
LOCK_NAME = ".ivhs-installed-packages.json"


class InstallerError(RuntimeError):
    pass


def load_catalog() -> dict[str, Any]:
    try:
        data = json.loads(CATALOG.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise InstallerError(f"Cannot read package catalog: {exc}") from exc
    if data.get("schema_version") != 1 or not isinstance(data.get("packages"), list):
        raise InstallerError("Unsupported catalog schema.")
    ids = [item.get("id") for item in data["packages"]]
    if any(not isinstance(value, str) or not value for value in ids) or len(set(ids)) != len(ids):
        raise InstallerError("Catalog package IDs must be unique non-empty strings.")
    for item in data["packages"]:
        item.setdefault("sources", [])
        item.setdefault("requires", [])
        item.setdefault("type", "application")
    return data


def package_map(catalog: dict[str, Any]) -> dict[str, dict[str, Any]]:
    return {item["id"]: item for item in catalog["packages"]}


def safe_source(relative: str) -> Path:
    raw = ROOT / relative
    if raw.is_symlink():
        raise InstallerError(f"Symbolic links are not accepted as package sources: {relative}")
    source = raw.resolve()
    try:
        source.relative_to(ROOT)
    except ValueError as exc:
        raise InstallerError(f"Source escapes repository root: {relative}") from exc
    if not source.exists():
        raise InstallerError(f"Package source does not exist: {relative}")
    return source


def package_available(item: dict[str, Any]) -> bool:
    if item.get("installable", True) is False:
        return False
    try:
        for path in item.get("sources", []):
            safe_source(path)
        build = item.get("build")
        if build:
            system = build.get("system")
            path_key = {"cmake": "source_dir", "cargo": "manifest_path", "python-project": "source_dir"}
            if system not in path_key:
                return False
            safe_source(build.get(path_key[system], "." if system != "cargo" else ""))
        return bool(item.get("sources") or build)
    except InstallerError:
        return False


def resolve_selection(ids: list[str], packages: dict[str, dict[str, Any]]) -> list[str]:
    ordered: list[str] = []
    visiting: set[str] = set()
    visited: set[str] = set()

    def visit(package_id: str) -> None:
        if package_id not in packages:
            raise InstallerError(f"Unknown package: {package_id}")
        if package_id in visiting:
            raise InstallerError(f"Dependency cycle at package: {package_id}")
        if package_id in visited:
            return
        item = packages[package_id]
        if not package_available(item):
            raise InstallerError(item.get("reason") or f"Package is not independently installable: {package_id}")
        visiting.add(package_id)
        for dependency in item.get("requires", []):
            visit(dependency)
        visiting.remove(package_id)
        visited.add(package_id)
        ordered.append(package_id)

    for package_id in ids:
        visit(package_id)
    return ordered


def digest(path: Path) -> str:
    value = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            value.update(chunk)
    return value.hexdigest()


def build_package(item: dict[str, Any], stage: Path) -> None:
    build = item.get("build")
    if not build:
        return
    system = build["system"]
    if system == "cmake":
        source = safe_source(build.get("source_dir", "."))
        build_dir = stage / ".build"
        configure = ["cmake", "-S", str(source), "-B", str(build_dir)]
        configure.extend(str(arg) for arg in build.get("configure_args", []))
        subprocess.run(configure, check=True, cwd=ROOT)
        command = ["cmake", "--build", str(build_dir), "--config", "Release", "--target", build["target"]]
        if build.get("parallel", True):
            command.extend(["--parallel", str(build.get("jobs", 2))])
        subprocess.run(command, check=True, cwd=ROOT)
    elif system == "cargo":
        manifest = safe_source(build["manifest_path"])
        target_dir = stage / ".cargo-target"
        env = os.environ.copy()
        env["CARGO_TARGET_DIR"] = str(target_dir)
        subprocess.run(["cargo", "build", "--release", "--manifest-path", str(manifest)],
                       check=True, cwd=ROOT, env=env)
        binary_name = build.get("binary_name")
        if binary_name:
            name = binary_name + (".exe" if os.name == "nt" else "")
            binary = target_dir / "release" / name
            if binary.is_file():
                (stage / "bin").mkdir(exist_ok=True)
                shutil.copy2(binary, stage / "bin" / name)
    elif system == "python-project":
        source = safe_source(build.get("source_dir", "."))
        python_dir = stage / "python"
        python_dir.mkdir()
        subprocess.run([sys.executable, "-m", "pip", "install", "--no-deps",
                        "--target", str(python_dir), str(source)], check=True, cwd=ROOT)


def copy_bundle(item: dict[str, Any], stage: Path) -> list[dict[str, str]]:
    records: list[dict[str, str]] = []
    for source_rel in item.get("sources", []):
        source = safe_source(source_rel)
        target = stage / source_rel
        target.parent.mkdir(parents=True, exist_ok=True)
        if source.is_dir():
            shutil.copytree(source, target, ignore=shutil.ignore_patterns(
                ".git", "__pycache__", ".pytest_cache", "build", "dist", ".venv",
                "venv", "node_modules", ".DS_Store"))
            records.append({"source": source_rel, "target": str(target)})
        else:
            shutil.copy2(source, target)
            records.append({"source": source_rel, "target": str(target), "sha256": digest(target)})
    return records


def read_lock(target: Path) -> dict[str, Any]:
    path = target / LOCK_NAME
    if not path.exists():
        return {"schema_version": 1, "packages": {}}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise InstallerError(f"Installed-package registry is invalid: {exc}") from exc
    if data.get("schema_version") != 1 or not isinstance(data.get("packages"), dict):
        raise InstallerError("Installed-package registry has an unsupported schema.")
    return data


def write_lock(target: Path, data: dict[str, Any]) -> None:
    data["updated_at"] = datetime.now(timezone.utc).isoformat()
    temporary = target / f"{LOCK_NAME}.tmp"
    temporary.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    os.replace(temporary, target / LOCK_NAME)


def install(ids: list[str], target: Path, catalog: dict[str, Any]) -> None:
    selected = resolve_selection(ids, package_map(catalog))
    target = target.expanduser().resolve()
    target.mkdir(parents=True, exist_ok=True)
    lock = read_lock(target)
    for package_id in selected:
        if package_id in lock["packages"] or (target / package_id).exists():
            raise InstallerError(f"Package already exists in destination: {package_id}")

    staged_ids: list[str] = []
    try:
        for package_id in selected:
            item = package_map(catalog)[package_id]
            temporary = Path(tempfile.mkdtemp(prefix=f".{package_id}-", dir=target))
            try:
                records = copy_bundle(item, temporary)
                build_package(item, temporary)
                metadata = {
                    "id": package_id,
                    "name": item.get("name", package_id),
                    "version": item.get("version", "0.1.0"),
                    "type": item.get("type", "application"),
                    "entrypoint": item.get("entrypoint"),
                    "installed_at": datetime.now(timezone.utc).isoformat(),
                    "source_repository": catalog.get("repository", {}).get("url"),
                    "files": records,
                    "build": item.get("build"),
                }
                (temporary / ".ivhs-package.json").write_text(
                    json.dumps(metadata, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
                os.replace(temporary, target / package_id)
                staged_ids.append(package_id)
                lock["packages"][package_id] = {
                    "name": metadata["name"], "version": metadata["version"],
                    "type": metadata["type"], "files": records,
                }
            except Exception:
                shutil.rmtree(temporary, ignore_errors=True)
                raise
        write_lock(target, lock)
    except Exception:
        for package_id in staged_ids:
            shutil.rmtree(target / package_id, ignore_errors=True)
        raise

    print(f"Installed {len(selected)} package(s) to {target}")
    for package_id in selected:
        print(f"  + {package_id}")
    print("No installed application was launched.")


def verify(target: Path) -> int:
    target = target.expanduser().resolve()
    lock = read_lock(target)
    failed = 0
    if not lock["packages"]:
        print(f"No packages registered in {target}")
        return 0
    for package_id, metadata in lock["packages"].items():
        folder = target / package_id
        status = "OK" if folder.is_dir() else "MISSING"
        for record in metadata.get("files", []):
            copied = Path(record["target"])
            if not copied.exists():
                status = "MISSING"
                break
            if record.get("sha256") and copied.is_file() and digest(copied) != record["sha256"]:
                status = "MODIFIED"
                break
        print(f"{status:8} {package_id}")
        failed += status != "OK"
    return int(failed > 0)


def remove(ids: list[str], target: Path) -> None:
    target = target.expanduser().resolve()
    lock = read_lock(target)
    for package_id in ids:
        if package_id not in lock["packages"]:
            raise InstallerError(f"Package is not registered as installed: {package_id}")
        folder = (target / package_id).resolve()
        try:
            folder.relative_to(target)
        except ValueError as exc:
            raise InstallerError(f"Unsafe removal path: {package_id}") from exc
        if folder.exists():
            shutil.rmtree(folder)
        del lock["packages"][package_id]
    write_lock(target, lock)
    print(f"Removed {len(ids)} package(s) from {target}")


def show_catalog(catalog: dict[str, Any]) -> None:
    print(f"{catalog.get('repository', {}).get('name', 'Repository')} — packages")
    for item in catalog["packages"]:
        state = "READY" if package_available(item) else "EMBEDDED"
        print(f"[{state:8}] {item['id']:<26} {item.get('name', item['id'])} ({item.get('type', 'application')})")
        if item.get("reason"):
            print(f"           {item['reason']}")


def launch_gui(catalog: dict[str, Any]) -> None:
    try:
        import tkinter as tk
        from tkinter import filedialog, messagebox, ttk
    except ImportError as exc:
        raise InstallerError("Tkinter is unavailable; use the CLI installer.") from exc

    repo = catalog.get("repository", {}).get("name", "Repository")
    root = tk.Tk()
    root.title(f"{repo} — Package Installer")
    root.geometry("780x650")
    root.minsize(620, 500)
    style = ttk.Style(root)
    if "clam" in style.theme_names():
        style.theme_use("clam")

    outer = ttk.Frame(root, padding=18)
    outer.pack(fill="both", expand=True)
    ttk.Label(outer, text=f"{repo} Package Installer", font=("TkDefaultFont", 18, "bold")).pack(anchor="w")
    ttk.Label(outer, text="Выберите отдельные приложения и компоненты для установки. Ничего не запускается автоматически.").pack(anchor="w", pady=(4, 14))

    target_var = tk.StringVar(value=str(Path.home() / "Applications" / repo))
    target_row = ttk.Frame(outer)
    target_row.pack(fill="x", pady=(0, 12))
    ttk.Label(target_row, text="Папка установки:").pack(side="left")
    ttk.Entry(target_row, textvariable=target_var).pack(side="left", fill="x", expand=True, padx=8)
    ttk.Button(target_row, text="Обзор…",
               command=lambda: target_var.set(filedialog.askdirectory() or target_var.get())).pack(side="right")

    canvas = tk.Canvas(outer, highlightthickness=0)
    scroll = ttk.Scrollbar(outer, orient="vertical", command=canvas.yview)
    list_frame = ttk.Frame(canvas)
    list_frame.bind("<Configure>", lambda _event: canvas.configure(scrollregion=canvas.bbox("all")))
    canvas.create_window((0, 0), window=list_frame, anchor="nw")
    canvas.configure(yscrollcommand=scroll.set)
    canvas.pack(side="left", fill="both", expand=True)
    scroll.pack(side="right", fill="y")

    choices: dict[str, Any] = {}
    items = package_map(catalog)
    for item in catalog["packages"]:
        available = package_available(item)
        row = ttk.Frame(list_frame, padding=(6, 8))
        row.pack(fill="x", expand=True)
        selected = tk.BooleanVar(value=False)
        choices[item["id"]] = selected
        ttk.Checkbutton(row, variable=selected, state="normal" if available else "disabled").pack(side="left", anchor="n", padx=(0, 8))
        body = ttk.Frame(row)
        body.pack(side="left", fill="x", expand=True)
        kind = "Приложение" if item.get("type", "application") == "application" else "Компонент"
        if not available:
            kind += " · встроен в родительское приложение"
        ttk.Label(body, text=f"{item.get('name', item['id'])} — {kind}",
                  font=("TkDefaultFont", 10, "bold")).pack(anchor="w")
        ttk.Label(body, text=item.get("description", item.get("reason", "")),
                  wraplength=650).pack(anchor="w", pady=(2, 0))
        ttk.Separator(list_frame, orient="horizontal").pack(fill="x")

    def selected_ids() -> list[str]:
        return [package_id for package_id, variable in choices.items() if variable.get()]

    def do_install() -> None:
        ids = selected_ids()
        if not ids:
            messagebox.showinfo("Установка", "Выберите хотя бы один доступный пакет.")
            return
        try:
            install(ids, Path(target_var.get()), catalog)
        except Exception as exc:
            messagebox.showerror("Ошибка установки", str(exc))
            return
        messagebox.showinfo("Установка завершена", f"Установлено пакетов: {len(ids)}\n{target_var.get()}\n\nПрограммы не запускались.")

    footer = ttk.Frame(outer)
    footer.pack(fill="x", pady=(12, 0))
    ttk.Button(footer, text="Установить выбранные", command=do_install).pack(side="right")
    ttk.Button(footer, text="Выбрать всё доступное",
               command=lambda: [variable.set(package_available(items[package_id])) for package_id, variable in choices.items()]).pack(side="left")
    root.mainloop()


def main() -> int:
    parser = argparse.ArgumentParser(description="Selective installer for child apps and optional components.")
    parser.add_argument("action", nargs="?", choices=("gui", "list", "install", "verify", "remove"), default="gui")
    parser.add_argument("packages", nargs="*")
    parser.add_argument("--target", type=Path, default=Path.home() / "Applications")
    parser.add_argument("--all", action="store_true", help="Install every available package")
    args = parser.parse_args()
    try:
        catalog = load_catalog()
        if args.action == "gui":
            launch_gui(catalog)
        elif args.action == "list":
            show_catalog(catalog)
        elif args.action == "install":
            ids = args.packages or ([p["id"] for p in catalog["packages"] if package_available(p)] if args.all else [])
            if not ids:
                parser.error("install requires package IDs or --all")
            install(ids, args.target, catalog)
        elif args.action == "verify":
            return verify(args.target)
        elif args.action == "remove":
            if not args.packages:
                parser.error("remove requires package IDs")
            remove(args.packages, args.target)
    except InstallerError as exc:
        print(f"installer error: {exc}", file=sys.stderr)
        return 2
    except (OSError, subprocess.CalledProcessError) as exc:
        print(f"installation failed: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
