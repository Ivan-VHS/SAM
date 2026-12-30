"""Sovereign Tk/ttk theme adapter."""
from __future__ import annotations
import tkinter as tk
from tkinter import ttk
THEME_NAME = "Sovereign"
TOKENS = {"canvas":"#08090B","surface":"#111417","raised":"#171B1F","elevated":"#20252A","border":"#343A40","text":"#F5F6F4","secondary":"#D5D9D8","muted":"#A4ACB0","disabled":"#747D82","accent":"#F4D34E","accent_hover":"#FFE27A","accent_ink":"#101113","success":"#85C99A","warning":"#E6B968","danger":"#E17D75","info":"#8DBBD2"}
def sovereign_palette():
    """Return a copy of semantic palette tokens."""
    return dict(TOKENS)
def apply_sovereign_theme(root: tk.Misc, *, density: str = "comfortable") -> ttk.Style:
    """Apply Sovereign defaults without rebuilding the existing widget tree."""
    if density not in {"comfortable","compact"}: raise ValueError("invalid density")
    c=TOKENS; row=30 if density=="comfortable" else 25; pad=8 if density=="comfortable" else 5
    style=ttk.Style(root)
    try: style.theme_use("clam")
    except tk.TclError: pass
    root.configure(background=c["canvas"])
    style.configure(".",background=c["canvas"],foreground=c["text"],font=("Segoe UI",10),borderwidth=0)
    style.configure("TFrame",background=c["canvas"])
    style.configure("Sovereign.Surface.TFrame",background=c["surface"])
    style.configure("TLabel",background=c["canvas"],foreground=c["text"])
    style.configure("Sovereign.Muted.TLabel",background=c["surface"],foreground=c["muted"])
    style.configure("Sovereign.Title.TLabel",background=c["canvas"],foreground=c["text"],font=("Segoe UI Semibold",20))
    style.configure("TButton",background=c["raised"],foreground=c["text"],padding=(14,pad),borderwidth=1,relief="flat")
    style.map("TButton",background=[("active",c["elevated"]),("disabled",c["surface"])],foreground=[("disabled",c["disabled"])])
    style.configure("Sovereign.Primary.TButton",background=c["accent"],foreground=c["accent_ink"],padding=(16,pad),font=("Segoe UI Semibold",10))
    style.map("Sovereign.Primary.TButton",background=[("active",c["accent_hover"]),("disabled",c["raised"])],foreground=[("disabled",c["muted"])])
    style.configure("TEntry",fieldbackground=c["surface"],foreground=c["text"],insertcolor=c["accent"],bordercolor=c["border"],padding=8)
    style.configure("TCombobox",fieldbackground=c["surface"],foreground=c["text"],background=c["raised"],arrowcolor=c["accent"],padding=7)
    style.configure("Treeview",background=c["surface"],fieldbackground=c["surface"],foreground=c["text"],rowheight=row,borderwidth=0)
    style.configure("Treeview.Heading",background=c["raised"],foreground=c["muted"],font=("Segoe UI Semibold",9),relief="flat",padding=(10,pad))
    style.map("Treeview",background=[("selected","#3B3520")],foreground=[("selected",c["text"])])
    style.configure("TNotebook",background=c["canvas"],borderwidth=0)
    style.configure("TNotebook.Tab",background=c["raised"],foreground=c["secondary"],padding=(14,8))
    style.map("TNotebook.Tab",background=[("selected",c["surface"])],foreground=[("selected",c["accent"])])
    style.configure("TProgressbar",troughcolor=c["raised"],background=c["accent"],bordercolor=c["border"])
    return style
__all__=["THEME_NAME","TOKENS","apply_sovereign_theme","sovereign_palette"]
