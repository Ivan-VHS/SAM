# SAM Native Merge Control Room

A native Tk workbench for the repository's local pull-request eligibility fixtures.

## Run

```sh
python desktop/sam_control_room.py
```

Import the same JSON fixture array used by the local policy workbench. The desktop app applies the documented title, CI, approval, thread, intent and blocking-label gates.

## Safety boundary

This application is local and read-only. It does not call GitHub, request auto-merge, merge pull requests, bypass checks, or modify repository state.