"""Unified SAM application entry point.

Run without arguments to open the local-only Control Center. Pass CLI commands
to use the same SAM policy and repository-control tooling.
"""
from __future__ import annotations

import sys
from collections.abc import Sequence

from sam_app import main as ui_main
from tools.samctl import main as cli_main


def main(argv: Sequence[str] | None = None) -> int:
    arguments = list(sys.argv[1:] if argv is None else argv)
    if not arguments:
        return int(ui_main([]))
    if arguments[0] in {"ui", "gui", "dashboard"}:
        return int(ui_main(arguments[1:]))
    if arguments[0] in {"cli", "ctl"}:
        arguments = arguments[1:]
    return int(cli_main(arguments))


if __name__ == "__main__":
    raise SystemExit(main())
