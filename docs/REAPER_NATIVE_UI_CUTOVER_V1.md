# Reaper-native UI cutover

## Current verified boundary

This repository records its HTML routes in web-surfaces/manifest.rpr and maps
each route to a Reaper scene descriptor. The CI coverage job verifies that
every tracked HTML entry has one manifest row, every source route exists, and
every referenced Reaper scene file is present.

A mapped scene is a semantic migration artifact. It is not proof that the
page's complete CSS styling, JavaScript behavior, native input handling, or
pixel output has already been reproduced.

## Required ownership

- Reaper (.rpr) owns page identity, navigation, view state, semantic
  components, focus order, accessibility names, capability declarations,
  application policies, and deterministic domain decisions.
- The product's existing native core owns product-specific computation,
  persistence, audio, hardware, game, or research behavior as appropriate.
- The native host owns windows, event delivery, text shaping, clipboard,
  dialogs, accessibility bridge, DPI, rendering, and device access.
- HTML/CSS/JS remains a compatibility surface until the native host passes
  behavior and visual parity. Do not delete it just because a Reaper scene
  descriptor exists.

## Cutover gates

1. Every page route is mapped to a Reaper scene; CI enforces this mapping.
2. Every linked style and script has an explicit owner and a migration decision.
3. Interactive behavior is moved to Reaper policy/domain modules or to the
   existing native product core. JavaScript build, test, CI, tooling, and
   validation scripts are not UI code and should remain in their appropriate
   toolchain.
4. A native renderer consumes the Reaper scene model and reports unsupported
   components instead of silently dropping them.
5. Native keyboard/pointer input, focus, accessibility, text shaping,
   responsive layout, high-DPI behavior, and capability checks are tested.
6. The native build and packaged application pass smoke tests and visual /
   behavioral regression checks on supported platforms.
7. Only then may an HTML/CSS/JS application surface be removed or reduced to
   a generated compatibility export. Static documentation and public product
   pages need an explicit publication replacement before removal.

## Verification

Run:

    python tools/validate_reaper_ui_coverage.py
    python tools/validate_reaper_ui_coverage.py --json

The validator intentionally reports CSS/JS and native-renderer parity as
NOT VERIFIED. Route coverage must not be mistaken for a completed cutover.
