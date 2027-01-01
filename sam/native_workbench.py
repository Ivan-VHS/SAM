"""Native Tk/ttk operator surface for SAM.

The workbench is intentionally local and read-only. Remote GitHub writes stay
behind the canonical policy gate and actuator; this window only inspects
local status and runs the local verification command.
"""
from __future__ import annotations

import json
import queue
import subprocess
import sys
import threading
import tkinter as tk
from pathlib import Path
from tkinter import ttk

from .actuator.service import build_overview

ROOT = Path(__file__).resolve().parents[1]
COLORS = {
    "canvas": "#08090B",
    "surface": "#12161B",
    "raised": "#1B222A",
    "floating": "#252F39",
    "border": "#3B4652",
    "text": "#F3F5F7",
    "muted": "#B5BEC8",
    "accent": "#FFE06A",
    "success": "#8BD6A8",
    "warning": "#E8BE70",
    "danger": "#E58B87",
}


def _event_caption(event: object) -> str:
    if not isinstance(event, dict):
        return str(event)
    kind = event.get("event_type") or event.get("type") or event.get("kind") or "EVENT"
    timestamp = event.get("created_at") or event.get("timestamp") or ""
    subject = event.get("subject") or event.get("repository") or event.get("detail") or ""
    parts = [str(value) for value in (timestamp, kind, subject) if value]
    return "  ·  ".join(parts) or json.dumps(event, ensure_ascii=False, sort_keys=True)


class SamNativeWorkbench(tk.Tk):
    """Compact local dashboard for the SAM control plane."""

    def __init__(self) -> None:
        super().__init__()
        self.title("SAM · Native Control Center")
        self.geometry("1280x820")
        self.minsize(980, 640)
        self.configure(background=COLORS["canvas"])
        self._jobs: queue.Queue[tuple[str, object]] = queue.Queue()
        self._busy = False
        self._cards: dict[str, tuple[tk.Label, tk.Label]] = {}
        self._style()
        self._build()
        self.refresh()
        self.after(100, self._drain_jobs)

    def _style(self) -> None:
        style = ttk.Style(self)
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass
        style.configure(".", background=COLORS["canvas"], foreground=COLORS["text"],
                        font=("Segoe UI", 10), borderwidth=0)
        style.configure("TFrame", background=COLORS["canvas"])
        style.configure("Glass.TFrame", background=COLORS["raised"], relief="ridge",
                        borderwidth=1, padding=(12, 10))
        style.configure("Inset.TFrame", background=COLORS["surface"], relief="solid",
                        borderwidth=1, padding=(10, 8))
        style.configure("TLabel", background=COLORS["canvas"], foreground=COLORS["text"])
        style.configure("Glass.TLabel", background=COLORS["raised"], foreground=COLORS["text"])
        style.configure("Muted.TLabel", background=COLORS["canvas"], foreground=COLORS["muted"])
        style.configure("TButton", background=COLORS["floating"], foreground=COLORS["text"],
                        bordercolor=COLORS["border"], padding=(13, 8), focusthickness=2,
                        focuscolor=COLORS["accent"])
        style.map("TButton", background=[("active", "#34414E"), ("pressed", COLORS["surface"])],
                  foreground=[("disabled", "#77828D")])
        style.configure("Primary.TButton", background=COLORS["accent"], foreground="#171717",
                        padding=(15, 9), font=("Segoe UI Semibold", 10))
        style.map("Primary.TButton", background=[("active", "#FFF0A0"), ("disabled", "#776A3C")])
        style.configure("Treeview", background=COLORS["surface"], fieldbackground=COLORS["surface"],
                        foreground=COLORS["text"], rowheight=34, borderwidth=0)
        style.configure("Treeview.Heading", background=COLORS["raised"], foreground=COLORS["muted"],
                        relief="flat", padding=(10, 8), font=("Segoe UI Semibold", 9))
        style.map("Treeview", background=[("selected", "#514524")],
                  foreground=[("selected", COLORS["text"])])

    def _build(self) -> None:
        shell = tk.Frame(self, background=COLORS["canvas"], padx=24, pady=20)
        shell.pack(fill="both", expand=True)
        header = ttk.Frame(shell, style="Glass.TFrame")
        header.pack(fill="x")
        title_stack = tk.Frame(header, background=COLORS["raised"])
        title_stack.pack(side="left", padx=4, pady=2)
        tk.Label(title_stack, text="SAM", background=COLORS["raised"], foreground=COLORS["accent"],
                 font=("Segoe UI Black", 22)).pack(anchor="w")
        tk.Label(title_stack, text="POLICY-FIRST MERGE CONTROL PLANE",
                 background=COLORS["raised"], foreground=COLORS["muted"],
                 font=("Cascadia Mono", 9, "bold")).pack(anchor="w", pady=(2, 0))
        self.state_label = tk.Label(header, text="CHECKING LOCAL STATE",
                                    background=COLORS["floating"], foreground=COLORS["accent"],
                                    padx=12, pady=8, font=("Cascadia Mono", 9, "bold"))
        self.state_label.pack(side="right", padx=4)

        mode = tk.Frame(shell, background=COLORS["surface"], highlightbackground=COLORS["border"],
                        highlightthickness=1, padx=13, pady=10)
        mode.pack(fill="x", pady=(12, 14))
        tk.Label(mode, text="LOCAL READ-ONLY  /  REMOTE WRITES DISABLED",
                 background=COLORS["surface"], foreground=COLORS["accent"],
                 font=("Cascadia Mono", 9, "bold")).pack(side="left")
        tk.Label(mode, text="All remote actuation remains behind SAM policy and the audited GitHub adapter.",
                 background=COLORS["surface"], foreground=COLORS["muted"]).pack(side="right")

        metrics = tk.Frame(shell, background=COLORS["canvas"])
        metrics.pack(fill="x", pady=(0, 14))
        for index, (key, heading) in enumerate((
            ("state", "CONTROL PLANE"),
            ("architecture", "ARCHITECTURE"),
            ("ledger", "EVENT LEDGER"),
            ("remote", "REMOTE ACTUATION"),
        )):
            metrics.grid_columnconfigure(index, weight=1, uniform="metric")
            card = tk.Frame(metrics, background=COLORS["raised"], highlightbackground=COLORS["border"],
                            highlightthickness=1, padx=14, pady=12)
            card.grid(row=0, column=index, sticky="nsew", padx=(0 if index == 0 else 8, 0))
            tk.Label(card, text=heading, background=COLORS["raised"], foreground=COLORS["muted"],
                     font=("Cascadia Mono", 8, "bold")).pack(anchor="w")
            value = tk.Label(card, text="—", background=COLORS["raised"], foreground=COLORS["accent"],
                             font=("Segoe UI Semibold", 17))
            value.pack(anchor="w", pady=(7, 2))
            note = tk.Label(card, text="Waiting for local evidence", background=COLORS["raised"],
                            foreground=COLORS["muted"], font=("Segoe UI", 9))
            note.pack(anchor="w")
            self._cards[key] = (value, note)

        workspace = ttk.Frame(shell)
        workspace.pack(fill="both", expand=True)
        workspace.columnconfigure(0, weight=3)
        workspace.columnconfigure(1, weight=2)
        workspace.rowconfigure(0, weight=1)

        modules_panel = tk.Frame(workspace, background=COLORS["surface"],
                                 highlightbackground=COLORS["border"], highlightthickness=1,
                                 padx=12, pady=12)
        modules_panel.grid(row=0, column=0, sticky="nsew", padx=(0, 8))
        tk.Label(modules_panel, text="CONTROL-PLANE MODULES", background=COLORS["surface"],
                 foreground=COLORS["accent"], font=("Cascadia Mono", 9, "bold")).pack(anchor="w", pady=(0, 9))
        self.module_tree = ttk.Treeview(modules_panel, columns=("state", "detail"),
                                        show="tree headings", selectmode="browse")
        self.module_tree.heading("#0", text="MODULE")
        self.module_tree.heading("state", text="STATE")
        self.module_tree.heading("detail", text="RESPONSIBILITY")
        self.module_tree.column("#0", width=205, minwidth=150)
        self.module_tree.column("state", width=112, minwidth=95)
        self.module_tree.column("detail", width=420, minwidth=180)
        self.module_tree.pack(fill="both", expand=True)

        activity_panel = tk.Frame(workspace, background=COLORS["surface"],
                                  highlightbackground=COLORS["border"], highlightthickness=1,
                                  padx=12, pady=12)
        activity_panel.grid(row=0, column=1, sticky="nsew", padx=(8, 0))
        tk.Label(activity_panel, text="RECENT EVIDENCE", background=COLORS["surface"],
                 foreground=COLORS["accent"], font=("Cascadia Mono", 9, "bold")).pack(anchor="w", pady=(0, 9))
        self.events = tk.Listbox(activity_panel, background=COLORS["surface"], foreground=COLORS["text"],
                                 selectbackground="#514524", selectforeground=COLORS["text"],
                                 borderwidth=0, highlightthickness=0, activestyle="none",
                                 font=("Segoe UI", 9))
        self.events.pack(fill="both", expand=True)
        self.events.insert("end", "No local events loaded.")

        footer = ttk.Frame(shell)
        footer.pack(fill="x", pady=(12, 0))
        self.refresh_button = ttk.Button(footer, text="Refresh evidence", command=self.refresh)
        self.refresh_button.pack(side="left")
        self.verify_button = ttk.Button(footer, text="Verify local contracts", style="Primary.TButton",
                                        command=self.run_verification)
        self.verify_button.pack(side="left", padx=(8, 0))
        self.status_text = tk.StringVar(value="Ready · no remote write action is available in this window")
        ttk.Label(footer, textvariable=self.status_text, style="Muted.TLabel").pack(side="right")

        output_panel = tk.Frame(shell, background=COLORS["surface"], highlightbackground=COLORS["border"],
                                highlightthickness=1, padx=10, pady=8)
        output_panel.pack(fill="x", pady=(10, 0))
        tk.Label(output_panel, text="LOCAL VERIFICATION OUTPUT", background=COLORS["surface"],
                 foreground=COLORS["muted"], font=("Cascadia Mono", 8, "bold")).pack(anchor="w")
        self.output = tk.Text(output_panel, height=5, wrap="word", background="#0B0E12",
                              foreground=COLORS["text"], insertbackground=COLORS["accent"],
                              selectbackground="#514524", borderwidth=0, highlightthickness=0,
                              font=("Cascadia Mono", 9))
        self.output.pack(fill="x", pady=(6, 0))
        self.output.insert("1.0", "Local checks have not been run in this session.")
        self.output.configure(state="disabled")

    def _set_card(self, key: str, value: str, note: str, color: str | None = None) -> None:
        value_label, note_label = self._cards[key]
        value_label.configure(text=value, foreground=color or COLORS["accent"])
        note_label.configure(text=note)

    def refresh(self) -> None:
        try:
            data = build_overview(ROOT)
        except Exception as exc:  # Keep the shell usable when evidence is incomplete.
            self.state_label.configure(text="ATTENTION REQUIRED", foreground=COLORS["warning"])
            self.status_text.set(f"Could not refresh local evidence: {exc}")
            return

        state = str(data.get("state", "UNKNOWN"))
        architecture = data.get("architecture", {})
        ledger = data.get("ledger", {})
        architecture_valid = bool(architecture.get("valid"))
        ledger_valid = bool(ledger.get("valid"))
        self.state_label.configure(
            text=state.replace("_", " "),
            foreground=COLORS["success"] if state == "OPERATIONAL" else COLORS["warning"],
        )
        self._set_card("state", state.replace("_", " "),
                       f"{data.get('application', 'SAM')} · spec {data.get('spec_version', '—')}",
                       COLORS["success"] if state == "OPERATIONAL" else COLORS["warning"])
        self._set_card("architecture", f"{architecture.get('rule_count', 0)} rules",
                       f"{architecture.get('violation_count', 0)} violations",
                       COLORS["success"] if architecture_valid else COLORS["warning"])
        self._set_card("ledger", f"{ledger.get('count', 0)} events",
                       "Hash chain valid" if ledger_valid else str(ledger.get("error", "Ledger needs review")),
                       COLORS["success"] if ledger_valid else COLORS["warning"])
        self._set_card("remote", "DISABLED", "Read-only operator surface", COLORS["success"])

        self.module_tree.delete(*self.module_tree.get_children())
        for module in data.get("modules", []):
            if isinstance(module, dict):
                self.module_tree.insert("", "end", text=module.get("name", module.get("id", "Module")),
                                        values=(module.get("state", "UNKNOWN"), module.get("detail", "")))
        self.events.delete(0, "end")
        recent = data.get("recent_events", [])
        if recent:
            for event in recent:
                self.events.insert("end", _event_caption(event))
        else:
            self.events.insert("end", "No events recorded.")
        self.status_text.set("Refreshed local policy, architecture and ledger evidence.")
        self._set_output(
            f"Application: {data.get('application', 'SAM')}\n"
            f"Mode: {data.get('mode', 'UNKNOWN')}\n"
            f"Configuration valid: {data.get('config_valid', False)}\n"
            f"Architecture valid: {architecture_valid}\n"
            f"Event ledger valid: {ledger_valid}\n"
            "Remote writes enabled: False"
        )

    def run_verification(self) -> None:
        if self._busy:
            return
        self._busy = True
        self.verify_button.configure(state="disabled")
        self.status_text.set("Running the local read-only contract verifier…")
        self._set_output("Verification is running. The GUI remains responsive.")
        command = [
            sys.executable, str(ROOT / "tools" / "samctl.py"),
            "verify", "--repo", str(ROOT), "--format", "text",
        ]

        def worker() -> None:
            try:
                result = subprocess.run(command, cwd=ROOT, text=True, capture_output=True,
                                        timeout=90, check=False)
                payload: object = {
                    "returncode": result.returncode,
                    "stdout": result.stdout,
                    "stderr": result.stderr,
                }
            except (OSError, subprocess.TimeoutExpired) as exc:
                payload = {"error": str(exc)}
            self._jobs.put(("verify", payload))

        threading.Thread(target=worker, name="sam-local-verifier", daemon=True).start()

    def _drain_jobs(self) -> None:
        try:
            while True:
                kind, payload = self._jobs.get_nowait()
                if kind == "verify":
                    self._busy = False
                    self.verify_button.configure(state="normal")
                    if isinstance(payload, dict) and "error" in payload:
                        self.status_text.set(f"Verification could not run: {payload['error']}")
                        self._set_output(str(payload["error"]))
                    elif isinstance(payload, dict):
                        passed = int(payload.get("returncode", 1)) == 0
                        output = str(payload.get("stdout", "")).strip()
                        errors = str(payload.get("stderr", "")).strip()
                        self.status_text.set("Local verification passed." if passed else "Local verification reported blockers.")
                        self._set_output("\n".join(part for part in (output, errors) if part)
                                         or "Verifier completed without textual output.")
                        self.refresh()
        except queue.Empty:
            pass
        self.after(100, self._drain_jobs)

    def _set_output(self, value: str) -> None:
        self.output.configure(state="normal")
        self.output.delete("1.0", "end")
        self.output.insert("1.0", value)
        self.output.configure(state="disabled")


def main() -> int:
    application = SamNativeWorkbench()
    application.mainloop()
    return 0


__all__ = ["SamNativeWorkbench", "main"]
