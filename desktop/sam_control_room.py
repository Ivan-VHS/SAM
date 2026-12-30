"""SAM native Merge Control Room — local, read-only PR eligibility workbench."""
from __future__ import annotations

import json
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

BLOCKING_LABELS = {"do-not-merge", "wip", "hold", "security-review-pending"}
CONVENTIONAL_KINDS = {"feat", "fix", "chore", "perf", "refactor", "test", "docs", "ci", "revert"}

def conventional_title(title: object) -> bool:
    if not isinstance(title, str) or not title or title.strip() != title:
        return False
    colon = title.find(":")
    if colon < 1 or not title[colon + 1:].strip():
        return False
    header = title[:colon]
    if header.endswith("!"):
        header = header[:-1]
    open_paren = header.find("(")
    if open_paren >= 0:
        if not header.endswith(")") or open_paren == 0 or open_paren == len(header) - 2:
            return False
        header = header[:open_paren]
    return header in CONVENTIONAL_KINDS

def eligibility(pr: object) -> tuple[bool, str]:
    if not isinstance(pr, dict):
        return False, "Invalid record"
    raw_labels = pr.get("labels", [])
    labels = raw_labels if isinstance(raw_labels, list) else []
    try:
        approvals = int(pr.get("approvals", 0) or 0)
        required_approvals = max(1, int(pr.get("requiredApprovals", 0) or 0))
    except (TypeError, ValueError, OverflowError):
        return False, "Invalid approval count"
    gates = (
        (bool(pr.get("open")), "PR is not open"),
        (not bool(pr.get("draft")), "Draft PR"),
        (bool(pr.get("checksPresent")), "Required checks are missing"),
        (bool(pr.get("ciGreen")), "CI is not green"),
        (bool(pr.get("threadsResolved")), "Review threads remain unresolved"),
        (approvals >= required_approvals, "Approval threshold not met"),
        (bool(pr.get("autoMergeIntent")), "Auto-merge intent is missing"),
        (not any(str(label).lower() in BLOCKING_LABELS for label in labels), "Blocking label is present"),
        (conventional_title(pr.get("title")), "Title is not conventional"),
    )
    for passed, reason in gates:
        if not passed:
            return False, reason
    return True, "All local gates passed"

class MergeControlRoom(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title("SAM / Merge Control Room")
        self.geometry("1360x820")
        self.minsize(1040, 680)
        self.configure(bg="#080808")
        self.records: list[dict] = []
        self._build()
        self._refresh_metrics()

    def _build(self) -> None:
        style = ttk.Style(self)
        style.theme_use("clam")
        style.configure(".", font=("Segoe UI", 10), background="#141414", foreground="#EAF0F8")
        style.configure("TFrame", background="#080808")
        style.configure("Panel.TFrame", background="#141414", relief="ridge", borderwidth=1)
        style.configure("TLabel", background="#141414", foreground="#EAF0F8")
        style.configure("Muted.TLabel", foreground="#B8B8B8")
        style.configure("Hero.TLabel", background="#080808", foreground="#F2F6FC", font=("Segoe UI Semibold", 24))
        style.configure("Accent.TButton", background="#FFE600", foreground="#07121F", padding=(14, 9), borderwidth=0)
        style.map("Accent.TButton", background=[("active", "#FFF29A"), ("pressed", "#D7BA00")])
        style.configure("TButton", background="#202020", foreground="#EAF0F8", padding=(12, 8))
        style.map("TButton", background=[("active", "#2A3D56"), ("pressed", "#172438")])
        style.configure("Treeview", background="#101010", fieldbackground="#101010", foreground="#EAF0F8", rowheight=34, borderwidth=0)
        style.configure("Treeview.Heading", background="#202020", foreground="#E6E6E6", padding=(11, 9), relief="flat",
                        font=("Segoe UI Semibold", 9))
        style.map("Treeview.Heading", background=[("active", "#303030")], foreground=[("active", "#FFFFFF")])
        style.map("Treeview", background=[("selected", "#3B3300")], foreground=[("selected", "#FFFFFF")])

        shell = ttk.Frame(self, padding=20)
        shell.pack(fill="both", expand=True)
        header = ttk.Frame(shell)
        header.pack(fill="x", pady=(0, 16))
        ttk.Label(header, text="SAM", style="Hero.TLabel").pack(side="left")
        ttk.Label(header, text="MERGE CONTROL ROOM   /   LOCAL EVIDENCE ONLY", style="Muted.TLabel").pack(side="left", padx=18, pady=(10, 0))
        ttk.Button(header, text="Import fixture JSON", style="Accent.TButton", command=self.import_records).pack(side="right")
        ttk.Button(header, text="Export audit", command=self.export_report).pack(side="right", padx=8)

        metrics = ttk.Frame(shell)
        metrics.pack(fill="x", pady=(0, 14))
        self.metric_values = {}
        for key, label, tint in (("total", "PULL REQUESTS", "#FFE600"), ("ready", "ELIGIBLE", "#75D7A4"), ("blocked", "BLOCKED", "#F0B86B")):
            card = ttk.Frame(metrics, style="Panel.TFrame", padding=(16, 12))
            card.pack(side="left", fill="x", expand=True, padx=(0, 9))
            ttk.Label(card, text=label, style="Muted.TLabel").pack(anchor="w")
            value = tk.Label(card, text="0", bg="#141414", fg=tint, font=("Segoe UI Semibold", 24))
            value.pack(anchor="w", pady=(4, 0))
            self.metric_values[key] = value

        body = ttk.Frame(shell)
        body.pack(fill="both", expand=True)
        left = ttk.Frame(body, style="Panel.TFrame", padding=12)
        left.pack(side="left", fill="both", expand=True)
        ttk.Label(left, text="QUEUE CANDIDATES", font=("Segoe UI Semibold", 11)).pack(anchor="w", pady=(0, 9))
        columns = ("repository", "number", "title", "decision")
        self.table = ttk.Treeview(left, columns=columns, show="headings", selectmode="browse")
        for col, title, width in (("repository", "Repository", 180), ("number", "PR", 54), ("title", "Title", 380), ("decision", "Gate", 112)):
            self.table.heading(col, text=title)
            self.table.column(col, width=width, anchor="w")
        self.table.pack(fill="both", expand=True)
        self.table.bind("<<TreeviewSelect>>", self.inspect_selection)

        right = ttk.Frame(body, style="Panel.TFrame", padding=16)
        right.pack(side="left", fill="y", padx=(12, 0))
        right.configure(width=330)
        right.pack_propagate(False)
        ttk.Label(right, text="ELIGIBILITY INSPECTOR", font=("Segoe UI Semibold", 11)).pack(anchor="w")
        self.detail_title = tk.Label(right, text="No record selected", bg="#141414", fg="#FFFFFF", anchor="w", justify="left", wraplength=285, font=("Segoe UI Semibold", 14))
        self.detail_title.pack(fill="x", pady=(16, 10))
        self.detail = tk.Text(right, height=18, wrap="word", bg="#090909", fg="#CAD7E7", insertbackground="#FFE600", relief="flat", padx=12, pady=12, font=("Cascadia Mono", 9))
        self.detail.pack(fill="both", expand=True)
        self.detail.insert("1.0", "Import a local fixture JSON file to inspect gate evidence.\n\nNo GitHub API calls, merge actions or auto-merge requests are made by this workbench.")
        self.detail.configure(state="disabled")

        footer = ttk.Label(shell, text="READ-ONLY LOCAL EVALUATION   ·   NO NETWORK   ·   NO MERGE SIDE EFFECTS", style="Muted.TLabel")
        footer.pack(fill="x", pady=(12, 0))

    def import_records(self) -> None:
        path = filedialog.askopenfilename(title="Open SAM fixture JSON", filetypes=(("JSON files", "*.json"), ("All files", "*.*")))
        if not path:
            return
        try:
            payload = json.loads(Path(path).read_text(encoding="utf-8"))
            if isinstance(payload, dict):
                payload = payload.get("records", payload.get("pullRequests", []))
            if not isinstance(payload, list) or any(not isinstance(item, dict) for item in payload):
                raise ValueError("Expected a JSON array of pull-request records.")
        except (OSError, json.JSONDecodeError, ValueError) as error:
            messagebox.showerror("Import failed", str(error), parent=self)
            return
        self.records = payload
        self._render()
        self._refresh_metrics()

    def _render(self) -> None:
        self.table.delete(*self.table.get_children())
        for index, record in enumerate(self.records):
            allowed, reason = eligibility(record)
            self.table.insert("", "end", iid=str(index), values=(
                record.get("repository", "—"), record.get("number", "—"),
                record.get("title", "Untitled"), "ELIGIBLE" if allowed else "BLOCKED",
            ), tags=("ready" if allowed else "blocked",))
        self.table.tag_configure("ready", foreground="#8DE0B5")
        self.table.tag_configure("blocked", foreground="#F0B86B")

    def _refresh_metrics(self) -> None:
        results = [eligibility(item)[0] for item in self.records]
        self.metric_values["total"].configure(text=str(len(results)))
        self.metric_values["ready"].configure(text=str(sum(results)))
        self.metric_values["blocked"].configure(text=str(len(results) - sum(results)))

    def inspect_selection(self, _event=None) -> None:
        selected = self.table.selection()
        if not selected:
            return
        record = self.records[int(selected[0])]
        allowed, reason = eligibility(record)
        labels = record.get("labels", []) if isinstance(record.get("labels", []), list) else []
        facts = [
            f"REPOSITORY  {record.get('repository', '—')}",
            f"PULL REQUEST #{record.get('number', '—')}",
            "",
            f"DECISION    {'ELIGIBLE' if allowed else 'BLOCKED'}",
            f"REASON      {reason}",
            "",
            f"OPEN        {bool(record.get('open'))}",
            f"DRAFT       {bool(record.get('draft'))}",
            f"CHECKS      present={bool(record.get('checksPresent'))} green={bool(record.get('ciGreen'))}",
            f"REVIEWS     {record.get('approvals', 0)} / {record.get('requiredApprovals', 1)}",
            f"THREADS     resolved={bool(record.get('threadsResolved'))}",
            f"INTENT      {bool(record.get('autoMergeIntent'))}",
            f"LABELS      {', '.join(map(str, labels)) or 'none'}",
            "",
            "This is a local fixture evaluation, not a live repository status.",
        ]
        self.detail_title.configure(text=str(record.get("title", "Untitled")))
        self.detail.configure(state="normal")
        self.detail.delete("1.0", "end")
        self.detail.insert("1.0", "\n".join(facts))
        self.detail.configure(state="disabled")

    def export_report(self) -> None:
        if not self.records:
            messagebox.showinfo("Nothing to export", "Import a local fixture set first.", parent=self)
            return
        path = filedialog.asksaveasfilename(title="Save SAM audit report", defaultextension=".json", filetypes=(("JSON files", "*.json"),))
        if not path:
            return
        output = []
        for record in self.records:
            allowed, reason = eligibility(record)
            output.append({"repository": record.get("repository"), "number": record.get("number"), "title": record.get("title"), "eligible": allowed, "reason": reason})
        try:
            Path(path).write_text(json.dumps({"schema": "sam.local-audit.v1", "records": output}, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        except OSError as error:
            messagebox.showerror("Export failed", str(error), parent=self)
            return
        messagebox.showinfo("Audit exported", f"Saved locally to {path}", parent=self)

if __name__ == "__main__":
    MergeControlRoom().mainloop()
