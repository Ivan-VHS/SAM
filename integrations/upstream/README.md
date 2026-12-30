# SAM Unified Product Mesh: SAM + Ynifed + MEMENTO

This directory is the namespaced import target for the source snapshots supplied in the SAM unified integration bundle. The source trees remain separate from SAM core and from one another so their build and runtime dependencies do not collide.

- **Ynifed** (`integrations/upstream/Ynifed/`, MIT): decision archive, YNI read-only federation language, database-only `.ynq` profiles, Reaper-owned Nexus contracts and the alpha Ynifed-Core proof compiler.
- **MEMENTO** (`integrations/upstream/MEMENTO/`, Apache-2.0): local-first RIFT domain, typed lifecycle, Capsule persistence/recovery, deterministic notifications and native/desktop workbench sources.

The full snapshots, original licenses, source notices and SHA-256 manifest are in `SAM_UNIFIED_MESH_2026-12-23.zip`. Apply the bundle with `python apply_to_sam.py --sam-root /path/to/SAM`. The installer refuses conflicting files and is idempotent for identical snapshots.

SAM remains the only owner of GitHub merge policy and auto-merge. Ynifed supplies decision evidence but cannot approve or merge a PR. MEMENTO remains local-first; no background sync, remote persistence or notification delivery is introduced. The browser frontend is a catalogue and runbook, not a claim that native desktop applications run in the browser.
