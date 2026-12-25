# SAM / MERGE CONTROL — Reaper semantic view (2027)

**Source:** `ui/2027/sam_view.rpr`  
**Shared Reaper modules:** `ui/2027/frameworks/`  
**Branch:** `ui/2027-visual-shell`

## What this source describes

A policy-first merge queue: illustrative PR rows, fail-closed gates and a local dry-run preview.

The .rpr program composes a 1600×900 logical-pixel scene using the existing Reaper Graphics Minimums v1 and System Graphics Minimums v1 contracts. The scene uses a product-specific theme identifier (`theme:sam.operations.2027`); the owning native host is responsible for resolving semantic roles to the product palette, typography, spacing and local assets.

## Run the semantic composition

Install the Reaper reference runtime, then run from the repository root:

```sh
python -m reaper --check ui/2027/sam_view.rpr
python -m reaper ui/2027/sam_view.rpr
```

The expected output marker is `SAM_UI_2027_RPR_PACKET_READY`.

## Honest implementation boundary

The program validates and returns a renderer-neutral scene packet. The packet deliberately reports `not_rendered`, `native_host_adapter_required` and `no_input_dispatch`. It does not claim that pixels were drawn or that a product service was called.

Buttons and menu entries carry command keys only. Device operations, audio rendering, game combat, filesystem changes, privileged actions and GitHub writes remain owned by their product host and are not invoked while the scene is composed.

The HTML page at `ui/2027/index.html` remains a browser preview. The .rpr source is the semantic composition layer intended for later native-host integration.

## Layout contract

- Desktop reference canvas: 1600×900 logical pixels (16:9).
- Window bounds: resizable, with a compact fallback minimum of 1024×576.
- The native host must reflow or scroll content when the work area cannot preserve 16:9; it must not crop content.
- Accessibility roles, names, enabled state and command keys are part of the semantic node tree.
- No neon styling or remote asset/font dependency is required.
