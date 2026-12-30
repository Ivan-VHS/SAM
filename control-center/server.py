#!/usr/bin/env python3
"""Compatibility launcher for the former Control Center server path.

The browser server has been retired. This entry point now opens the native
SAM desktop application and retains the service exports for older imports.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from sam.control_center import *  # noqa: F401,F403,E402


def main() -> int:
    from sam_app import main as native_main
    return native_main(["ui"])


if __name__ == "__main__":
    raise SystemExit(main())
