#!/usr/bin/env python3
"""Native desktop entry point for the SAM control plane.

The application UI is built with Tk/ttk and reads the same application-facing
models as the CLI. It does not start an HTTP server, expose a local web API,
or launch a browser.
"""
from __future__ import annotations

import argparse
import ipaddress
import json
import queue
import subprocess
import sys
import threading
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent

CONTROL_COMMANDS: dict[str, tuple[str, ...]] = {
    "verify": ("verify",),
    "audit": ("audit",),
    "doctor": ("doctor",),
    "fleet-list": ("fleet", "list"),
    "fleet-audit": ("fleet", "audit"),
    "fleet-dry-run": ("fleet", "dry-run"),
    "language-info": ("language", "info"),
    "language-install": ("language", "install"),
    "language-verify": ("language", "verify"),
    "language-uninstall": ("language", "uninstall"),
    "integration-validate": ("integration", "validate"),
    "integration-compile": ("integration", "compile"),
    "admin-validate": ("admin", "validate"),
    "checks-list": ("admin", "checks", "list"),
    "cli-list": ("admin", "cli", "list"),
    "cleanup-preview": ("admin", "cleanup"),
}

DESKTOP_ACTIONS = (
    ("verify", "Verify"),
    ("audit", "Audit"),
    ("doctor", "Doctor"),
    ("fleet-list", "List fleet"),
    ("fleet-audit", "Audit fleet"),
    ("fleet-dry-run", "Fleet dry run"),
    ("integration-validate", "Validate integrations"),
    ("admin-validate", "Validate admin"),
    ("checks-list", "List checks"),
    ("cli-list", "List CLI commands"),
    ("cleanup-preview", "Preview cleanup"),
    ("language-info", "Language info"),
    ("language-verify", "Verify language"),
)


def validate_loopback_host(value: str) -> str:
    """Retain the old validation helper for scripts importing this symbol.

    The native desktop application no longer binds a network socket.
    """
    if value.lower() == "localhost":
        return value
    try:
        address = ipaddress.ip_address(value)
    except ValueError as exc:
        raise ValueError("Use 127.0.0.1, ::1 or localhost") from exc
    if not address.is_loopback:
        raise ValueError("SAM does not accept non-loopback network addresses")
    return value


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Run SAM's native desktop control center or a samctl command."
    )
    parser.add_argument(
        "command",
        nargs="?",
        default="ui",
        choices=("ui", *CONTROL_COMMANDS.keys()),
        help="native desktop control center or a SAM control-plane command",
    )
    # Retained as hidden compatibility switches for existing launch scripts.
    # They are not used by the native application and are rejected with CLI actions.
    parser.add_argument("--host", default="127.0.0.1", help=argparse.SUPPRESS)
    parser.add_argument("--port", type=int, default=4170, help=argparse.SUPPRESS)
    parser.add_argument("--no-browser", action="store_true", help=argparse.SUPPRESS)
    return parser


def _command_argv(command: str, forwarded_args: list[str]) -> list[str] | None:
    """Return the canonical samctl argv, or None when the CLI is unavailable."""
    command_parts = CONTROL_COMMANDS.get(command)
    if command_parts is None:
        raise ValueError(f"unsupported SAM command: {command}")
    executable = ROOT / "tools" / "samctl.py"
    if not executable.is_file():
        return None
    return [sys.executable, str(executable), *command_parts, *forwarded_args]


def _run_control_command(command: str, forwarded_args: list[str]) -> int:
    """Route local operations through SAM's canonical samctl command set."""
    argv = _command_argv(command, forwarded_args)
    if argv is None:
        print(f"SAM CLI entrypoint is missing: {ROOT / 'tools' / 'samctl.py'}")
        return 2
    try:
        return subprocess.run(argv, cwd=ROOT, check=False).returncode
    except OSError as exc:
        print(f"Cannot start SAM control command: {exc}", file=sys.stderr)
        return 2


class SamDesktopApp:
    """Small native operator console over the existing SAM read models and CLI."""

    def __init__(self, root: Any) -> None:
        import tkinter as tk
        from tkinter import scrolledtext, ttk

        self.tk = tk
        self.ttk = ttk
        self.scrolledtext = scrolledtext
        self.root = root
        self.results: queue.Queue[tuple[str, int | None, str, str]] = queue.Queue()
        self.busy = False
        self.action_buttons: list[Any] = []
        self.module_table: Any = None
        self.event_view: Any = None
        self.output_view: Any = None

        root.title("SAM — Native Control Center")
        root.geometry("1240x820")
        root.minsize(940, 640)
        root.configure(background="#0b0d10")
        self._configure_styles()
        self._build_layout()
        self.refresh_overview()
        root.after(150, self._poll_results)

    def _configure_styles(self) -> None:
        style = self.ttk.Style(self.root)
        style.theme_use("clam")
        style.configure(".", background="#0b0d10", foreground="#f1f2f3",
                        font=("Segoe UI", 10))
        style.configure("TFrame", background="#0b0d10")
        style.configure("Panel.TFrame", background="#14181e")
        style.configure("TLabel", background="#0b0d10", foreground="#f1f2f3")
        style.configure("Muted.TLabel", background="#14181e", foreground="#a6afb8")
        style.configure("Accent.TLabel", background="#14181e", foreground="#f0d451",
                        font=("Segoe UI Semibold", 10))
        style.configure("Title.TLabel", font=("Segoe UI Semibold", 22),
                        foreground="#f4f4f0", background="#0b0d10")
        style.configure("State.TLabel", font=("Segoe UI Semibold", 10),
                        foreground="#f0d451", background="#0b0d10")
        style.configure("TButton", padding=(10, 7), background="#252c34",
                        foreground="#f1f2f3", borderwidth=0)
        style.map("TButton", background=[("active", "#333d48"), ("disabled", "#171b20")])
        style.configure("Treeview", background="#101419", fieldbackground="#101419",
                        foreground="#e7e9ec", rowheight=28, borderwidth=0)
        style.configure("Treeview.Heading", background="#202832", foreground="#cbd2d8",
                        relief="flat", font=("Segoe UI Semibold", 9))
        style.map("Treeview", background=[("selected", "#3b3520")],
                  foreground=[("selected", "#ffffff")])

    def _panel(self, parent: Any, padding: int = 14) -> Any:
        return self.ttk.Frame(parent, style="Panel.TFrame", padding=padding)

    def _build_layout(self) -> None:
        tk = self.tk
        ttk = self.ttk
        shell = ttk.Frame(self.root, padding=(22, 18))
        shell.pack(fill="both", expand=True)

        header = ttk.Frame(shell)
        header.pack(fill="x", pady=(0, 16))
        ttk.Label(header, text="SAM", style="Title.TLabel").pack(side="left")
        ttk.Label(header, text="NATIVE CONTROL CENTER", style="State.TLabel").pack(
            side="left", padx=(14, 0), pady=(7, 0))
        self.state_label = ttk.Label(header, text="Loading status…", style="State.TLabel")
        self.state_label.pack(side="right")
        ttk.Button(header, text="Refresh", command=self.refresh_overview).pack(
            side="right", padx=(0, 14))

        summary = self._panel(shell)
        summary.pack(fill="x", pady=(0, 12))
        self.summary_label = ttk.Label(summary, text="Loading SAM application state…",
                                       style="Accent.TLabel")
        self.summary_label.pack(anchor="w")
        self.metrics_label = ttk.Label(summary, text="", style="Muted.TLabel",
                                       wraplength=1120, justify="left")
        self.metrics_label.pack(anchor="w", pady=(7, 0))

        content = ttk.Frame(shell)
        content.pack(fill="both", expand=True)
        content.columnconfigure(0, weight=3)
        content.columnconfigure(1, weight=2)
        content.rowconfigure(0, weight=1)

        modules_panel = self._panel(content)
        modules_panel.grid(row=0, column=0, sticky="nsew", padx=(0, 8))
        ttk.Label(modules_panel, text="CONTROL-PLANE MODULES",
                  style="Accent.TLabel").pack(anchor="w", pady=(0, 10))
        columns = ("state", "name", "detail")
        self.module_table = ttk.Treeview(modules_panel, columns=columns,
                                         show="headings", height=12)
        self.module_table.heading("state", text="STATE")
        self.module_table.heading("name", text="MODULE")
        self.module_table.heading("detail", text="RESPONSIBILITY")
        self.module_table.column("state", width=142, minwidth=120, stretch=False)
        self.module_table.column("name", width=205, minwidth=150, stretch=False)
        self.module_table.column("detail", width=430, minwidth=220, stretch=True)
        self.module_table.pack(fill="both", expand=True)

        right = ttk.Frame(content)
        right.grid(row=0, column=1, sticky="nsew")
        actions_panel = self._panel(right)
        actions_panel.pack(fill="x", pady=(0, 8))
        ttk.Label(actions_panel, text="SAFE LOCAL OPERATIONS",
                  style="Accent.TLabel").pack(anchor="w", pady=(0, 10))
        action_grid = ttk.Frame(actions_panel, style="Panel.TFrame")
        action_grid.pack(fill="x")
        for index, (command, label) in enumerate(DESKTOP_ACTIONS):
            button = ttk.Button(action_grid, text=label,
                                 command=lambda selected=command: self.run_action(selected))
            button.grid(row=index // 2, column=index % 2, sticky="ew",
                        padx=(0, 6) if index % 2 == 0 else (6, 0),
                        pady=3)
            self.action_buttons.append(button)
        action_grid.columnconfigure(0, weight=1)
        action_grid.columnconfigure(1, weight=1)

        events_panel = self._panel(right)
        events_panel.pack(fill="both", expand=True)
        ttk.Label(events_panel, text="RECENT LOCAL EVENTS",
                  style="Accent.TLabel").pack(anchor="w", pady=(0, 8))
        self.event_view = scrolledtext.ScrolledText(
            events_panel, height=8, wrap="word", background="#101419",
            foreground="#dfe4e8", insertbackground="#f0d451",
            relief="flat", borderwidth=0, font=("Consolas", 9),
        )
        self.event_view.pack(fill="both", expand=True)
        self.event_view.configure(state="disabled")

        output_panel = self._panel(shell)
        output_panel.pack(fill="both", expand=False, pady=(12, 0))
        ttk.Label(output_panel, text="OPERATION OUTPUT",
                  style="Accent.TLabel").pack(anchor="w", pady=(0, 7))
        self.output_view = scrolledtext.ScrolledText(
            output_panel, height=7, wrap="word", background="#090c0f",
            foreground="#dfe4e8", insertbackground="#f0d451",
            relief="flat", borderwidth=0, font=("Consolas", 9),
        )
        self.output_view.pack(fill="both", expand=True)
        self.output_view.configure(state="disabled")
        self._set_text(self.event_view, "No local events have been recorded.")
        self._set_text(self.output_view,
                       "Ready. Select a read-only operation to inspect the SAM control plane.")

    @staticmethod
    def _status_text(value: object) -> str:
        if isinstance(value, bool):
            return "VALID" if value else "CHECK"
        if value is None:
            return "NOT CONFIGURED"
        return str(value).replace("_", " ")

    def _set_text(self, widget: Any, value: str) -> None:
        widget.configure(state="normal")
        widget.delete("1.0", "end")
        widget.insert("1.0", value)
        widget.configure(state="disabled")

    def refresh_overview(self) -> None:
        try:
            from sam.actuator.service import build_overview
            payload = build_overview(ROOT)
        except Exception as exc:
            self.state_label.configure(text="ATTENTION REQUIRED")
            self.summary_label.configure(text="SAM status could not be loaded.")
            self.metrics_label.configure(text=f"{type(exc).__name__}: {exc}")
            self._set_text(self.event_view, "Event ledger is unavailable.")
            return

        state = str(payload.get("state", "ATTENTION_REQUIRED"))
        self.state_label.configure(text=state.replace("_", " "))
        self.summary_label.configure(
            text=f"{payload.get('application', 'SAM')} · "
                 f"{payload.get('module', 'Control Plane')} · "
                 f"spec {payload.get('spec_version', 'unknown')}"
        )
        architecture = payload.get("architecture", {})
        ledger = payload.get("ledger", {})
        metrics = (
            f"Configuration: {self._status_text(payload.get('config_valid'))}    "
            f"Architecture: {self._status_text(architecture.get('valid'))} "
            f"({architecture.get('source_file_count', 0)} source files, "
            f"{architecture.get('violation_count', 0)} violations)    "
            f"Event ledger: {self._status_text(ledger.get('valid'))} "
            f"({ledger.get('count', 0)} records)    "
            f"Remote writes: {'ENABLED' if payload.get('remote_write_enabled') else 'DISABLED'}"
        )
        self.metrics_label.configure(text=metrics)

        for item in self.module_table.get_children():
            self.module_table.delete(item)
        for module in payload.get("modules", []):
            if not isinstance(module, dict):
                continue
            self.module_table.insert("", "end", values=(
                module.get("state", "UNKNOWN"),
                module.get("name", module.get("id", "Unnamed")),
                module.get("detail", ""),
            ))

        events = payload.get("recent_events", [])
        if isinstance(events, list) and events:
            event_lines = [json.dumps(item, ensure_ascii=False, sort_keys=True)
                           for item in events if isinstance(item, dict)]
            self._set_text(self.event_view, "\n".join(event_lines) or "No readable events.")
        else:
            self._set_text(self.event_view, "No local events have been recorded.")

    def run_action(self, command: str) -> None:
        if self.busy:
            return
        argv = _command_argv(command, [])
        if argv is None:
            self._set_text(self.output_view,
                           f"Cannot run {command}: tools/samctl.py is missing.")
            return

        self.busy = True
        for button in self.action_buttons:
            button.state(["disabled"])
        self._set_text(self.output_view, f"Running: {' '.join(argv[1:])}\n")

        def worker() -> None:
            try:
                completed = subprocess.run(
                    argv, cwd=ROOT, capture_output=True, text=True,
                    encoding="utf-8", errors="replace", timeout=180, check=False,
                )
                self.results.put((command, completed.returncode,
                                  completed.stdout, completed.stderr))
            except subprocess.TimeoutExpired as exc:
                stdout = exc.stdout.decode("utf-8", "replace") if isinstance(exc.stdout, bytes) else (exc.stdout or "")
                stderr = exc.stderr.decode("utf-8", "replace") if isinstance(exc.stderr, bytes) else (exc.stderr or "")
                self.results.put((command, 124, stdout, stderr + "\nOperation timed out after 180 seconds."))
            except OSError as exc:
                self.results.put((command, 2, "", f"{type(exc).__name__}: {exc}"))

        threading.Thread(target=worker, name=f"sam-{command}", daemon=True).start()

    def _poll_results(self) -> None:
        try:
            while True:
                command, exit_code, stdout, stderr = self.results.get_nowait()
                self.busy = False
                for button in self.action_buttons:
                    button.state(["!disabled"])
                state = "PASS" if exit_code == 0 else f"FAILED ({exit_code})"
                parts = [f"{command}: {state}"]
                if stdout.strip():
                    parts.append(stdout.rstrip())
                if stderr.strip():
                    parts.append("STDERR:\n" + stderr.rstrip())
                self._set_text(self.output_view, "\n\n".join(parts))
                self.refresh_overview()
        except queue.Empty:
            pass
        self.root.after(150, self._poll_results)


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args, forwarded_args = parser.parse_known_args(argv)
    if args.command != "ui":
        if args.host != "127.0.0.1" or args.port != 4170 or args.no_browser:
            parser.error("legacy UI options cannot be combined with a SAM control command")
        return _run_control_command(args.command, forwarded_args)
    if forwarded_args:
        parser.error("unexpected arguments for the native desktop UI")
    try:
        import tkinter as tk
        root = tk.Tk()
    except Exception as exc:
        print(f"Cannot start SAM native desktop UI: {type(exc).__name__}: {exc}",
              file=sys.stderr)
        return 2
    SamDesktopApp(root)
    try:
        root.mainloop()
    except KeyboardInterrupt:
        root.destroy()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
