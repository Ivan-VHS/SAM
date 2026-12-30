# System Control Center

Open the interactive navigator at [control-center/](control-center/). Its local validation entry point is `control-center/validate.py`.

The canonical component map, product boundaries, execution model and verification invariants are maintained in [ARCHITECTURE.md](ARCHITECTURE.md). Keep this file as a short navigation pointer; do not maintain a second component inventory here.


CLI entry points for language and guarded administration are routed through `tools/samctl.py`. Shortcuts include `python -m sam language-info`, `python -m sam integration-validate`, `python -m sam admin-validate`, `python -m sam checks-list`, `python -m sam cli-list` and `python -m sam cleanup-preview`. Destructive local operations remain available only through the canonical samctl command with explicit confirmation.
