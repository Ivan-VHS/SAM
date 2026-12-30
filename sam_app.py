#!/usr/bin/env python3
"""SAM native Control Center and guarded CLI entry point."""
from __future__ import annotations
import argparse
import json
import subprocess
import sys
import tkinter as tk
from pathlib import Path
from tkinter import ttk
from typing import Sequence
from sam.actuator.service import build_overview

ROOT = Path(__file__).resolve().parent
SAFE_COMMANDS = (
    ("Verify", ("verify", "--format", "text")),
    ("Fleet list", ("fleet", "list")),
    ("Fleet dry-run", ("fleet", "dry-run")),
    ("Registry", ("admin", "validate")),
    ("Integrations", ("integration", "validate")),
    ("Doctor", ("doctor",)),
    ("Reaper info", ("language", "info")),
)


class SamDesktopApp:
    """Native Tk surface over the existing SAM read model and samctl CLI."""
    def __init__(self, root: tk.Tk | None = None) -> None:
        self.root = root or tk.Tk()
        self.root.title("SAM · Gatehouse Control Center")
        self.root.geometry("1280x820")
        self.root.minsize(980, 640)
        self.root.configure(bg="#090B0D")
        self._build()
        self.refresh()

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
        style.configure("Hero.TLabel", background="#090B0D", foreground="#FFFFFF", font=("Segoe UI Semibold", 24))
        style.configure("Signal.TLabel", background="#151719", foreground="#FFD400")
        style.configure("Accent.TButton", background="#FFD400", foreground="#080808", padding=(12, 8))
        shell = ttk.Frame(self.root, padding=20)
        shell.pack(fill="both", expand=True)
        header = ttk.Frame(shell)
        header.pack(fill="x", pady=(0, 14))
        ttk.Label(header, text="SAM", style="Hero.TLabel").pack(side="left")
        ttk.Label(header, text="GATEHOUSE / LOCAL CONTROL PLANE").pack(side="left", padx=16, pady=(8, 0))
        self.state = tk.StringVar(value="LOADING")
        ttk.Label(header, textvariable=self.state).pack(side="right", pady=(8, 0))
        cards = ttk.Frame(shell)
        cards.pack(fill="x", pady=(0, 12))
        self.metrics: dict[str, tk.StringVar] = {}
        for name in ("CONFIG", "ARCHITECTURE", "EVENT LEDGER", "MODULES"):
            value = tk.StringVar(value="—")
            self.metrics[name] = value
            card = ttk.Frame(cards, style="Panel.TFrame", padding=12)
            card.pack(side="left", fill="x", expand=True, padx=(0, 7))
            ttk.Label(card, text=name, style="Signal.TLabel").pack(anchor="w")
            ttk.Label(card, textvariable=value, font=("Segoe UI Semibold", 16)).pack(anchor="w", pady=(5, 0))
        panes = ttk.Frame(shell)
        panes.pack(fill="both", expand=True)
        left = ttk.Frame(panes, style="Panel.TFrame", padding=12)
        left.pack(side="left", fill="both", expand=True, padx=(0, 7))
        right = ttk.Frame(panes, style="Panel.TFrame", padding=12)
        right.pack(side="left", fill="both", expand=True)
        ttk.Label(left, text="CONTROL-PLANE MODULES", style="Signal.TLabel").pack(anchor="w", pady=(0, 8))
        self.modules = ttk.Treeview(left, columns=("state", "detail"), show="tree headings")
        self.modules.heading("#0", text="MODULE")
        self.modules.heading("state", text="STATE")
        self.modules.heading("detail", text="PURPOSE")
        self.modules.column("#0", width=180, stretch=False)
        self.modules.column("state", width=120, stretch=False)
        self.modules.pack(fill="both", expand=True)
        ttk.Label(right, text="LOCAL EVIDENCE / COMMAND OUTPUT", style="Signal.TLabel").pack(anchor="w", pady=(0, 8))
        self.output = tk.Text(right, wrap="word", bg="#101214", fg="#E8E8E2", insertbackground="#FFD400",
                              relief="flat", padx=10, pady=10, font=("Consolas", 9), state="disabled")
        self.output.pack(fill="both", expand=True)
        ttk.Label(shell, text="SAFE OPERATIONS · READ-ONLY OR DRY-RUN").pack(anchor="w", pady=(12, 7))
        actions = ttk.Frame(shell)
        actions.pack(fill="x")
        ttk.Button(actions, text="Refresh", style="Accent.TButton", command=self.refresh).pack(side="left", padx=(0, 6))
        for label, command in SAFE_COMMANDS:
            ttk.Button(actions, text=label, command=lambda argv=command: self.run_command(argv)).pack(side="left", padx=(0, 5))
        ttk.Label(shell, text="Remote writes remain behind SAM policy gates; this UI does not bypass GitHub branch protection.").pack(anchor="w", pady=(8, 0))

    def _show(self, value: str) -> None:
        self.output.configure(state="normal")
        self.output.delete("1.0", "end")
        self.output.insert("1.0", value)
        self.output.configure(state="disabled")

    def refresh(self) -> None:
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

    def run_command(self, argv: Sequence[str]) -> None:
        try:
            result = subprocess.run([sys.executable, str(ROOT / "tools" / "samctl.py"), *argv],
                                    cwd=ROOT, text=True, capture_output=True, timeout=120, check=False)
        except (OSError, subprocess.TimeoutExpired) as exc:
            self._show(f"Command unavailable: {exc}")
            return
        output = result.stdout.strip()
        if result.stderr.strip():
            output = (output + "\n\nSTDERR\n" + result.stderr.strip()).strip()
        self._show(output or f"Command exited with status {result.returncode}; no output.")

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
