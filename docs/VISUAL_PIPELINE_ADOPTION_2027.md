# Visual Pipeline Adoption — SAM

**Role:** evidence-first delivery gates for graphics, shader, material and media changes.

## Adopted work

- Add a visual-change evidence profile to release policy: source asset hashes, build/tool versions, target backend, quality preset, scene seed, camera state, resolution, color-space and captured-output hashes.
- Define screenshot comparison gates with fixed reference scenes, deterministic inputs, pixel/structural metrics and an explicit review path for intentional art changes.
- Collect frame-time distributions, memory use, shader compile logs and asset-validation reports as PR evidence.
- Keep hardware-specific and driver-specific failures classified; do not treat one machine's screenshot as universal proof.
- Enforce accessibility captures: high contrast, reduced motion, color-vision simulation, keyboard focus and subtitle scaling where applicable.

## Acceptance gates

1. Every visual PR declares affected surfaces and supplies repeatable evidence or a reasoned non-visual exemption.
2. Baseline changes require reviewer approval and are versioned.
3. Performance results include configuration and percentile data.
4. CI does not silently update visual baselines.
5. Release readiness distinguishes passed, failed, skipped and unavailable hardware checks.
