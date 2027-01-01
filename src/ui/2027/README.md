# SAM Merge Control — UI 2027 Preview

**Path:** `ui/2027/index.html`  
**Branch:** `ui/2027-visual-shell`  
**Status:** Standalone visual shell / interactive preview — not a native-backend integration.

## Scope

A policy-first merge queue dashboard with illustrative PR rows, fail-closed gate summary and local-only dry-run panel.

## Design direction

High-contrast operations console; no GitHub API write is triggered by the shell.

The shell uses a responsive 16:9 desktop composition, with a compact stacked layout when the available viewport is too narrow or short. It is self-contained HTML/CSS/JavaScript and does not add third-party runtime dependencies.

## Run locally

Open `index.html` in a current desktop browser, or serve this directory:

```sh
python -m http.server 8080 --directory ui/2027
```

Then open `http://127.0.0.1:8080`.

## Interaction and integration boundary

Navigation, search/filter controls and labelled preview actions demonstrate the proposed interaction model. Product operations requiring a native service, database, device API, game engine, audio engine or GitHub adapter are intentionally not faked or invoked.

This increment does not replace existing native application windows, change backend permissions, or claim native feature parity. Integrate the view into the owning product host only after the corresponding application contracts, accessibility, error states and native interaction tests are connected.

## Visual contract

- No neon lighting or decorative glow effects.
- Strong contrast, restrained accent colour and compact information hierarchy.
- Keyboard-visible controls and clear active states.
- No important content cropped to preserve an aspect ratio.
- Long work areas remain scrollable; narrow work areas reflow.
