#!/usr/bin/env python3
"""SAM native Control Center and guarded CLI entry point."""
from __future__ import annotations

import argparse
import json
import queue
import subprocess
import sys
import threading
import tkinter as tk
from collections.abc import Callable, Sequence
from pathlib import Path
from tkinter import messagebox, simpledialog, ttk
from typing import Any

from sam import control_center as github_control
from sam.actuator.service import build_overview
from sam.native_actions import ACTION_HANDLERS, execute_action, preview_action

ROOT = Path(__file__).resolve().parent
SAFE_COMMANDS = (
    ("Verify", ("verify", "--format", "text")),
    ("Fleet list", ("fleet", "list")),
    ("Registry", ("admin", "validate")),
    ("Integrations", ("integration", "validate")),
    ("Doctor", ("doctor",)),
    ("Reaper info", ("language", "info")),
)


class SamDesktopApp:
    """Native Tk surface over SAM's existing local and GitHub control-plane services."""

    def __init__(self, root: tk.Tk | None = None) -> None:
        self.root = root or tk.Tk()
        self.root.title("SAM · Gatehouse Control Center")
        self.root.geometry("1440x920")
        self.root.minsize(1100, 720)
        self.root.configure(bg="#090B0D")
        self._events: queue.Queue[tuple[str, object, Callable[[object], None] | None, str | None]] = queue.Queue()
        self._busy = False
        self._tables: dict[str, ttk.Treeview] = {}
        self._build()
        self.refresh_local()
        self.root.after(100, self._poll_events)

    def _build(self) -> None:
        style = ttk.Style(self.root)
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass
        style.configure(".", background="#090B0D", foreground="#F4F3EE", font=("Segoe UI", 10))
        style.configure("TFrame", background="#090B0D")
        style.configure("Panel.TFrame", background="#151719", relief="solid", borderwidth=1)
        style.configure("TLabel", background="#151719", foreground="#F4F3EE")
        style.configure("Muted.TLabel", background="#090B0D", foreground="#A8AAAC")
        style.configure("Hero.TLabel", background="#090B0D", foreground="#FFFFFF", font=("Segoe UI Semibold", 24))
        style.configure("Signal.TLabel", background="#151719", foreground="#FFD400")
        style.configure("Accent.TButton", background="#FFD400", foreground="#080808", padding=(12, 8))
        style.configure("Treeview", background="#101214", fieldbackground="#101214",
                        foreground="#E8E8E2", rowheight=30, borderwidth=0)
        style.configure("Treeview.Heading", background="#202326", foreground="#FFD400",
                        padding=(8, 7), relief="flat")
        style.map("Treeview", background=[("selected", "#3B3520")],
                  foreground=[("selected", "#FFFFFF")])

        shell = ttk.Frame(self.root, padding=18)
        shell.pack(fill="both", expand=True)
        header = ttk.Frame(shell)
        header.pack(fill="x", pady=(0, 13))
        ttk.Label(header, text="SAM", style="Hero.TLabel").pack(side="left")
        ttk.Label(header, text="GATEHOUSE / LOCAL CONTROL PLANE",
                  style="Muted.TLabel").pack(side="left", padx=16, pady=(8, 0))
        self.state = tk.StringVar(value="READY")
        ttk.Label(header, textvariable=self.state, style="Muted.TLabel").pack(side="right", pady=(8, 0))

        metric_row = ttk.Frame(shell)
        metric_row.pack(fill="x", pady=(0, 12))
        self.metrics: dict[str, tk.StringVar] = {}
        for name in ("CONFIG", "ARCHITECTURE", "EVENT LEDGER", "MODULES"):
            value = tk.StringVar(value="—")
            self.metrics[name] = value
            card = ttk.Frame(metric_row, style="Panel.TFrame", padding=11)
            card.pack(side="left", fill="x", expand=True, padx=(0, 7))
            ttk.Label(card, text=name, style="Signal.TLabel").pack(anchor="w")
            ttk.Label(card, textvariable=value, font=("Segoe UI Semibold", 15)).pack(anchor="w", pady=(5, 0))

        repo_bar = ttk.Frame(shell)
        repo_bar.pack(fill="x", pady=(0, 8))
        ttk.Label(repo_bar, text="Repository scope", style="Muted.TLabel").pack(side="left", padx=(0, 8))
        try:
            repositories = ["All allow-listed repositories", *github_control.fleet()]
        except Exception:
            repositories = ["All allow-listed repositories"]
        self.repo_var = tk.StringVar(value=repositories[0])
        self.repo_select = ttk.Combobox(repo_bar, textvariable=self.repo_var,
                                        values=repositories, state="readonly", width=42)
        self.repo_select.pack(side="left")
        ttk.Button(repo_bar, text="Refresh local evidence",
                   style="Accent.TButton", command=self.refresh_local).pack(side="right")

        self.tabs = ttk.Notebook(shell)
        self.tabs.pack(fill="both", expand=True)
        self._build_overview_tab()
        self._build_collection_tab("fleet", "Fleet", ("repository", "name", "branch", "open_prs", "failed_runs", "archived"))
        self._build_collection_tab("pulls", "Pull Requests", ("repository", "number", "title", "state", "draft", "updated"))
        self._build_collection_tab("runs", "GitHub Actions", ("repository", "id", "workflow", "status", "conclusion", "branch"))
        self._build_collection_tab("issues", "Issues", ("repository", "number", "title", "state", "updated"))
        self._build_collection_tab("releases", "Releases", ("repository", "tag", "name", "draft", "published"))
        self._build_collection_tab("branches", "Branches", ("repository", "name", "sha", "protected"))
        self._build_audit_tab()
        self._build_operations_tab()
        self._build_guarded_actions_tab()

        footer = ttk.Frame(shell)
        footer.pack(fill="x", pady=(9, 0))
        ttk.Label(footer, text="GitHub remains authoritative for permissions, checks, reviews and merge outcomes.",
                  style="Muted.TLabel").pack(side="left")
        self.busy_text = tk.StringVar(value="Idle")
        ttk.Label(footer, textvariable=self.busy_text, style="Muted.TLabel").pack(side="right")

    def _build_overview_tab(self) -> None:
        page = ttk.Frame(self.tabs, padding=10)
        page.columnconfigure(0, weight=1)
        page.columnconfigure(1, weight=1)
        page.rowconfigure(1, weight=1)
        ttk.Label(page, text="LOCAL CONTROL-PLANE MODULES", style="Signal.TLabel").grid(row=0, column=0, sticky="w", pady=(0, 7))
        ttk.Label(page, text="LOCAL EVIDENCE / COMMAND OUTPUT", style="Signal.TLabel").grid(row=0, column=1, sticky="w", pady=(0, 7))
        self.modules = ttk.Treeview(page, columns=("state", "detail"), show="tree headings")
        self.modules.heading("#0", text="MODULE")
        self.modules.heading("state", text="STATE")
        self.modules.heading("detail", text="PURPOSE")
        self.modules.column("#0", width=185, stretch=False)
        self.modules.column("state", width=120, stretch=False)
        self.modules.column("detail", width=340)
        self.modules.grid(row=1, column=0, sticky="nsew", padx=(0, 6))
        self.output = tk.Text(page, wrap="word", bg="#101214", fg="#E8E8E2",
                              insertbackground="#FFD400", relief="flat", padx=10,
                              pady=10, font=("Consolas", 9), state="disabled")
        self.output.grid(row=1, column=1, sticky="nsew", padx=(6, 0))
        actions = ttk.Frame(page)
        actions.grid(row=2, column=0, columnspan=2, sticky="ew", pady=(9, 0))
        ttk.Button(actions, text="Refresh local model", style="Accent.TButton",
                   command=self.refresh_local).pack(side="left", padx=(0, 6))
        for label, argv in SAFE_COMMANDS:
            ttk.Button(actions, text=label,
                       command=lambda args=argv: self.run_command(args)).pack(side="left", padx=(0, 5))
        self.tabs.add(page, text="Overview")

    def _build_collection_tab(self, kind: str, title: str, columns: tuple[str, ...]) -> None:
        page = ttk.Frame(self.tabs, padding=10)
        page.rowconfigure(1, weight=1)
        page.columnconfigure(0, weight=1)
        toolbar = ttk.Frame(page)
        toolbar.grid(row=0, column=0, sticky="ew", pady=(0, 8))
        label = "Refresh fleet sample" if kind == "fleet" else f"Refresh {title.lower()} sample"
        ttk.Button(toolbar, text=label, style="Accent.TButton",
                   command=lambda key=kind: self.load_collection(key)).pack(side="left")
        ttk.Label(toolbar, text="First-page sample · unavailable permissions remain explicit",
                  style="Muted.TLabel").pack(side="left", padx=12)
        tree = ttk.Treeview(page, columns=columns, show="headings")
        headings = {
            "repository": "REPOSITORY", "name": "NAME", "branch": "DEFAULT BRANCH",
            "open_prs": "OPEN PRS", "failed_runs": "FAILED RUNS", "archived": "ARCHIVED",
            "number": "NUMBER", "title": "TITLE", "state": "STATE", "draft": "DRAFT",
            "updated": "UPDATED", "id": "RUN ID", "workflow": "WORKFLOW",
            "status": "STATUS", "conclusion": "CONCLUSION", "tag": "TAG",
            "published": "PUBLISHED", "sha": "COMMIT SHA", "protected": "PROTECTED",
        }
        for column in columns:
            tree.heading(column, text=headings.get(column, column.upper()))
            tree.column(column, width=150, minwidth=90, stretch=True)
        if "title" in columns or "name" in columns or "workflow" in columns:
            for column in ("title", "name", "workflow"):
                if column in columns:
                    tree.column(column, width=330, minwidth=180)
        tree.grid(row=1, column=0, sticky="nsew")
        ybar = ttk.Scrollbar(page, orient="vertical", command=tree.yview)
        ybar.grid(row=1, column=1, sticky="ns")
        tree.configure(yscrollcommand=ybar.set)
        self._tables[kind] = tree
        self.tabs.add(page, text=title)

    def _build_audit_tab(self) -> None:
        page = ttk.Frame(self.tabs, padding=10)
        page.rowconfigure(1, weight=1)
        page.columnconfigure(0, weight=1)
        toolbar = ttk.Frame(page)
        toolbar.grid(row=0, column=0, sticky="ew", pady=(0, 8))
        ttk.Button(toolbar, text="Local repository audit", style="Accent.TButton",
                   command=self.load_local_audit).pack(side="left", padx=(0, 6))
        ttk.Button(toolbar, text="Resource accounting",
                   command=self.load_resource_report).pack(side="left")
        self.audit_output = tk.Text(page, wrap="word", bg="#101214", fg="#E8E8E2",
                                    insertbackground="#FFD400", relief="flat", padx=10,
                                    pady=10, font=("Consolas", 9), state="disabled")
        self.audit_output.grid(row=1, column=0, sticky="nsew")
        self.tabs.add(page, text="Audit / Resources")

    def _build_operations_tab(self) -> None:
        page = ttk.Frame(self.tabs, padding=14)
        page.columnconfigure(0, weight=1)
        ttk.Label(page, text="MERGE POLICY / GUARDED OPERATIONS", style="Signal.TLabel").grid(row=0, column=0, sticky="w")
        ttk.Label(page, text="Dry-run evaluates the current allow-list and policy without requesting merges.").grid(row=1, column=0, sticky="w", pady=(8, 0))
        buttons = ttk.Frame(page)
        buttons.grid(row=2, column=0, sticky="w", pady=12)
        ttk.Button(buttons, text="Run fleet dry-run", style="Accent.TButton",
                   command=self.load_queue_dry_run).pack(side="left", padx=(0, 8))
        ttk.Button(buttons, text="Request eligible auto-merge",
                   command=self.request_auto_merge).pack(side="left")
        self.operation_output = tk.Text(page, wrap="word", bg="#101214", fg="#E8E8E2",
                                        insertbackground="#FFD400", relief="flat", padx=10,
                                        pady=10, font=("Consolas", 9), height=18, state="disabled")
        self.operation_output.grid(row=3, column=0, sticky="nsew")
        page.rowconfigure(3, weight=1)
        ttk.Label(page, text="The request still follows the existing SAM actuator; GitHub branch protection and required checks remain authoritative.",
                  style="Muted.TLabel").grid(row=4, column=0, sticky="w", pady=(8, 0))
        self.tabs.add(page, text="Operations")

    def _build_guarded_actions_tab(self) -> None:
        page = ttk.Frame(self.tabs, padding=14)
        page.columnconfigure(0, weight=1)
        page.rowconfigure(2, weight=1)
        ttk.Label(page, text="ADVANCED GUARDED ACTIONS", style="Signal.TLabel").grid(
            row=0, column=0, sticky="w"
        )
        ttk.Label(
            page,
            text="The action list is allow-listed in sam.native_actions and delegates to existing SAM services.",
        ).grid(row=1, column=0, sticky="w", pady=(6, 8))
        action_bar = ttk.Frame(page)
        action_bar.grid(row=2, column=0, sticky="nsew")
        action_bar.columnconfigure(0, weight=1)
        action_bar.rowconfigure(1, weight=1)
        self.action_var = tk.StringVar(value="create_branch")
        self.action_select = ttk.Combobox(
            action_bar, textvariable=self.action_var, values=tuple(sorted(ACTION_HANDLERS)),
            state="readonly",
        )
        self.action_select.grid(row=0, column=0, sticky="ew", pady=(0, 7))
        self.action_payload = tk.Text(
            action_bar, height=12, wrap="word", bg="#101214", fg="#E8E8E2",
            insertbackground="#FFD400", relief="flat", padx=10, pady=10,
            font=("Consolas", 9),
        )
        self.action_payload.grid(row=1, column=0, sticky="nsew")
        self.action_payload.insert(
            "1.0",
            json.dumps({"repo": "Ivan-VHS/SAM", "name": "feature/example", "base": "main"},
                       ensure_ascii=False, indent=2),
        )
        toolbar = ttk.Frame(page)
        toolbar.grid(row=3, column=0, sticky="ew", pady=(8, 0))
        ttk.Button(toolbar, text="Preview only", style="Accent.TButton",
                   command=self.preview_guarded_action).pack(side="left", padx=(0, 7))
        ttk.Button(toolbar, text="Apply with confirmation",
                   command=self.apply_guarded_action).pack(side="left")
        self.guard_output = tk.Text(
            page, height=8, wrap="word", bg="#101214", fg="#E8E8E2",
            insertbackground="#FFD400", relief="flat", padx=10, pady=10,
            font=("Consolas", 9), state="disabled",
        )
        self.guard_output.grid(row=4, column=0, sticky="ew", pady=(8, 0))
        self._pending_guarded_action: tuple[str, dict[str, object], str] | None = None
        self.tabs.add(page, text="Guarded Actions")

    def _selected_repo(self) -> str | None:
        value = self.repo_var.get()
        return None if value == "All allow-listed repositories" else value

    def _set_text(self, widget: tk.Text, value: str) -> None:
        widget.configure(state="normal")
        widget.delete("1.0", "end")
        widget.insert("1.0", value)
        widget.configure(state="disabled")

    def _show(self, value: str) -> None:
        self._set_text(self.output, value)

    def _start_task(self, label: str, action: Callable[[], object],
                    renderer: Callable[[object], None] | None = None) -> None:
        if self._busy:
            self.state.set("BUSY · one control-plane request at a time")
            return
        self._busy = True
        self.state.set(f"WORKING · {label}")
        self.busy_text.set(f"Running: {label}")

        def worker() -> None:
            try:
                value = action()
                self._events.put((label, value, renderer, None))
            except Exception as exc:
                self._events.put((label, None, renderer, str(exc)))

        threading.Thread(target=worker, name="sam-control-plane-read", daemon=True).start()

    def _poll_events(self) -> None:
        try:
            while True:
                label, value, renderer, error = self._events.get_nowait()
                self._busy = False
                self.busy_text.set("Idle")
                if error is not None:
                    self.state.set(f"ATTENTION · {label}")
                    output = f"{label} failed\n\n{error}\n\nNo successful result was recorded."
                    self._show(output)
                    if hasattr(self, "audit_output"):
                        self._set_text(self.audit_output, output)
                    if hasattr(self, "operation_output"):
                        self._set_text(self.operation_output, output)
                    continue
                self.state.set(f"READY · {label}")
                if renderer is not None:
                    renderer(value)
        except queue.Empty:
            pass
        self.root.after(100, self._poll_events)

    def _render_json(self, widget: tk.Text, value: object) -> None:
        self._set_text(widget, json.dumps(value, ensure_ascii=False, indent=2, default=str))

    def _render_table(self, kind: str, rows: object) -> None:
        tree = self._tables[kind]
        for row in tree.get_children():
            tree.delete(row)
        if not isinstance(rows, list):
            rows = rows.get("repositories", []) if isinstance(rows, dict) else []
        for index, item in enumerate(rows):
            if not isinstance(item, dict):
                continue
            repo = item.get("_repository", item.get("repository", ""))
            if kind == "fleet":
                values = (repo, item.get("name", ""), item.get("default_branch", ""),
                          item.get("open_prs", ""), item.get("failed_runs", ""),
                          "yes" if item.get("archived") else "no")
            elif kind == "pulls":
                values = (repo, item.get("number", ""), item.get("title", ""),
                          item.get("state", ""), "yes" if item.get("draft") else "no",
                          item.get("updated_at", ""))
            elif kind == "runs":
                values = (repo, item.get("id", ""), item.get("name", ""),
                          item.get("status", ""), item.get("conclusion", ""),
                          item.get("head_branch", ""))
            elif kind == "issues":
                values = (repo, item.get("number", ""), item.get("title", ""),
                          item.get("state", ""), item.get("updated_at", ""))
            elif kind == "releases":
                values = (repo, item.get("tag_name", ""), item.get("name", ""),
                          "yes" if item.get("draft") else "no", item.get("published_at", ""))
            else:
                commit = item.get("commit") if isinstance(item.get("commit"), dict) else {}
                values = (repo, item.get("name", ""), commit.get("sha", ""),
                          "yes" if item.get("protected") else "no")
            tree.insert("", "end", iid=f"{kind}-{index}", values=tuple(str(value or "") for value in values))

    def refresh_local(self) -> None:
        try:
            data = build_overview(ROOT)
        except Exception as exc:
            self.state.set("UNAVAILABLE")
            self._show(f"Could not read local SAM evidence: {exc}")
            return
        architecture, ledger = data.get("architecture", {}), data.get("ledger", {})
        modules = data.get("modules", [])
        self.state.set(str(data.get("state", "UNKNOWN")))
        self.metrics["CONFIG"].set("VALID" if data.get("config_valid") else "ATTENTION")
        self.metrics["ARCHITECTURE"].set("VALID" if architecture.get("valid") else "ATTENTION")
        self.metrics["EVENT LEDGER"].set(f"{ledger.get('count', 0)} EVENTS" if ledger.get("valid") else "ATTENTION")
        self.metrics["MODULES"].set(str(len(modules)))
        for row in self.modules.get_children():
            self.modules.delete(row)
        for module in modules:
            self.modules.insert("", "end", text=str(module.get("name", module.get("id", "module"))),
                                values=(module.get("state", "UNKNOWN"), module.get("detail", "")))
        events = [json.dumps(item, ensure_ascii=False, sort_keys=True) for item in data.get("recent_events", [])]
        if not events:
            events = ["No local events have been recorded."]
        events.extend(("", f"Mode: {data.get('mode', 'UNKNOWN')}",
                       f"Remote write enabled: {data.get('remote_write_enabled', False)}"))
        self._show("\n".join(events))

    def load_collection(self, kind: str) -> None:
        if kind == "fleet":
            action = github_control.overview
        elif kind == "branches":
            repo = self._selected_repo()
            if repo is None:
                messagebox.showinfo("Choose a repository", "Branch inventory is fetched for one repository at a time.", parent=self.root)
                return
            action = lambda: github_control.branches_for(repo)
        else:
            action = lambda: github_control.all_items(kind, self._selected_repo())
        self._start_task(f"{kind} collection", action,
                         renderer=lambda rows, selected=kind: self._render_table(selected, rows))

    def load_local_audit(self) -> None:
        self._start_task("local audit", github_control.local_audit,
                         renderer=lambda value: self._render_json(self.audit_output, value))

    def load_resource_report(self) -> None:
        self._start_task("resource accounting", github_control.resource_report,
                         renderer=lambda value: self._render_json(self.audit_output, value))

    def load_queue_dry_run(self) -> None:
        self._start_task("fleet dry-run", lambda: github_control.queue("dry-run"),
                         renderer=lambda value: self._render_json(self.operation_output, value))

    def request_auto_merge(self) -> None:
        confirmed = messagebox.askyesno(
            "Request GitHub Auto-Merge",
            "This requests GitHub Auto-Merge only for PRs admitted by the current SAM policy. "
            "It does not merge immediately, bypass reviews, bypass required checks or change branch protection.\n\nContinue?",
            parent=self.root,
        )
        if not confirmed:
            return
        self._start_task("auto-merge request", lambda: github_control.queue("request"),
                         renderer=lambda value: self._render_json(self.operation_output, value))

    def preview_guarded_action(self) -> None:
        action = self.action_var.get()
        source = self.action_payload.get("1.0", "end-1c")
        try:
            payload = json.loads(source)
            preview = preview_action(action, payload)
        except (json.JSONDecodeError, ValueError, TypeError) as exc:
            self._pending_guarded_action = None
            self._set_text(self.guard_output, f"PREVIEW REJECTED\n\n{exc}")
            return
        self._pending_guarded_action = (action, payload, source)
        self._render_json(self.guard_output, preview)
        self.state.set(f"PREVIEW READY · {action}")

    def apply_guarded_action(self) -> None:
        pending = self._pending_guarded_action
        current_source = self.action_payload.get("1.0", "end-1c")
        if pending is None or pending[0] != self.action_var.get() or pending[2] != current_source:
            messagebox.showinfo("Preview required", "Preview the current action and payload before applying it.", parent=self.root)
            return
        action, payload, _source = pending
        if not messagebox.askyesno(
            "Confirm guarded GitHub action",
            f"Invoke SAM service action '{action}' for the target shown in the preview?\n\n"
            "The owning SAM service performs its own allow-list, policy and state checks.",
            parent=self.root,
        ):
            return
        confirmation = simpledialog.askstring(
            "Typed confirmation",
            "Type APPLY to invoke this action. Any other input cancels.",
            parent=self.root,
        )
        if confirmation != "APPLY":
            self.state.set("CANCELLED · explicit APPLY confirmation not received")
            return
        self._pending_guarded_action = None
        self._start_task(
            f"guarded action · {action}",
            lambda: execute_action(action, payload, confirmation),
            renderer=lambda value: self._render_json(self.guard_output, value),
        )

    def run_command(self, argv: Sequence[str]) -> None:
        def run() -> object:
            result = subprocess.run([sys.executable, str(ROOT / "tools" / "samctl.py"), *argv],
                                    cwd=ROOT, text=True, capture_output=True,
                                    timeout=120, check=False)
            return {
                "exit_code": result.returncode,
                "stdout": result.stdout.strip(),
                "stderr": result.stderr.strip(),
            }
        self._start_task("samctl " + " ".join(argv), run,
                         renderer=lambda value: self._render_json(self.output, value))

    def run(self) -> None:
        self.root.mainloop()


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="sam", description="Run SAM's native Control Center or a guarded samctl command.")
    parser.add_argument("command", nargs="?", default="ui", help="ui, verify, audit, fleet-dry-run, doctor, ...")
    return parser


def _command_argv(command: str, forwarded: Sequence[str]) -> list[str] | None:
    script = ROOT / "tools" / "samctl.py"
    if not script.is_file():
        return None
    parts = ("fleet", "dry-run") if command == "fleet-dry-run" else (command,)
    return [sys.executable, str(script), *parts, *forwarded]


def _run_control_command(command: str, forwarded: Sequence[str]) -> int:
    argv = _command_argv(command, forwarded)
    if argv is None:
        print("ERROR: canonical tools/samctl.py entry point is missing.", file=sys.stderr)
        return 2
    try:
        return subprocess.run(argv, cwd=ROOT, check=False).returncode
    except OSError as exc:
        print(f"ERROR: cannot start samctl: {exc}", file=sys.stderr)
        return 2


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args, forwarded = parser.parse_known_args(None if argv is None else list(argv))
    if args.command == "ui":
        if forwarded:
            parser.error("unexpected arguments for native UI: " + " ".join(forwarded))
        SamDesktopApp().run()
        return 0
    if any(item in forwarded for item in ("--no-browser", "--host", "--port")):
        parser.error("browser/server options were removed; SAM runs as a native desktop application")
    return _run_control_command(args.command, forwarded)


if __name__ == "__main__":
    raise SystemExit(main())
