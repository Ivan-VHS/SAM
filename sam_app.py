#!/usr/bin/env python3
"""Launch SAM's native local Control Center."""

from __future__ import annotations

import argparse
import ipaddress


def validate_loopback_host(value: str) -> str:
    """Retain the legacy loopback validator for callers of the old local server."""
    if value.lower() == "localhost":
        return value
    try:
        address = ipaddress.ip_address(value)
    except ValueError as exc:
        raise ValueError("SAM binds to loopback only; use 127.0.0.1, ::1 or localhost") from exc
    if not address.is_loopback:
        raise ValueError("SAM binds to loopback only; remote network interfaces are not allowed")
    return value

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

def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Launch the native SAM Control Center.")
    parser.parse_args(argv)
    from sam.native_workbench import main as native_main
    return native_main()


if __name__ == "__main__":
    raise SystemExit(main())
