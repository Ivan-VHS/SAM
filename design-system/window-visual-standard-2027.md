# Window Visual Standard 2027

**Status:** shared production-facing UI contract  
**Version:** 1.0  
**Applies to:** desktop workspaces, top-level application windows, control rooms, editors, workbenches and external visual captures.

## 1. Composition

- Desktop application workspaces use a landscape **16:9** composition. The default reference window is **1600 × 900 logical pixels**.
- Keep the full application frame inside the monitor work area. Center the initial window and respect taskbars, safe areas and per-monitor DPI.
- Prefer a 16:9 window while the available work area permits it. When the available area is too short, narrow or portrait-oriented, reflow the interface and keep all controls reachable; never crop content to preserve the ratio.
- Long content scrolls inside its own panel. The outer shell, title bar and primary navigation remain stable.
- **DAK Anthem is explicitly exempt** from the 16:9 window-composition requirement and retains its own art direction and canvas ratio.

## 2. 8K-ready visual quality

- Use **7680 × 4320 (8K UHD, 16:9)** as the canonical visual-regression and high-resolution capture canvas.
- Keep runtime layout in logical pixels; do not equate physical pixels with logical pixels.
- Prefer SVG, vector icons, scalable paths, native text and resolution-independent primitives. Supply raster assets from high-resolution masters where raster is unavoidable.
- Never upscale a small bitmap and describe the interpolated result as new detail. Do not add fake texture, sharpen halos or excessive glow to simulate resolution.
- Respect the OS scaling factor and per-monitor DPI changes. Text, icons, dividers and focus indicators must remain crisp at 100%, 150%, 200% and 300% scaling.

## 3. 2027 visual language

- Use a Neo-Industrial construction system: precise grids, clear hierarchy, strong typography, purposeful spacing, crisp dividers and opaque content surfaces.
- Keep a dominant task surface, contextual inspector and collapsible secondary navigation where the product workflow benefits from them.
- Preserve each product's own brand, semantic colors, signature artwork and domain-specific data visualization.
- Use the shared signal accent for primary actions, active selection and focus—not as wallpaper or a substitute for status colors.
- Avoid ornamental glass over dense data, random gradients, excessive rounded cards, constant motion and decorative pseudo-telemetry.

## 4. Interaction and production readiness

- All actions must have visible hover, pressed, disabled, focus and error states where applicable.
- Use keyboard-visible focus and touch targets of at least 44 logical pixels where practical.
- Maintain readable contrast, accessible names, reduced-motion behavior and predictable keyboard navigation.
- Never hide data or controls behind a clipped panel. Give dense workspaces an internal scroll region with stable headers where useful.
- Keep visual state truthful: no fabricated progress, telemetry, success indicators or capability claims.

## 5. Visual verification matrix

Review the same application surface at 1920 × 1080, 2560 × 1440, 3840 × 2160 and 7680 × 4320. Also check 1366 × 768, 1280 × 720 and a narrow portrait viewport. Verify no unintended clipping, horizontal overflow, unreadable text, missing focus state or controls hidden behind the taskbar.

This document defines the target contract. A repository is **not** considered verified until its actual application surfaces have been inspected at the target sizes.
