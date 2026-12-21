# Kaskad Chromatic Harmony integration — SAM

**Status:** policy/data contract adapter; no new graphical runtime is claimed.  
**Canonical theory:** [Kaskad Chromatic Harmony v1](https://github.com/Ivan-VHS/Kaskad/blob/main/docs/KASKAD_CHROMATIC_HARMONY_THEORY_V1.md).

SAM is the policy and orchestration control plane, not a color-rendering engine. KCH is adopted for typed visual metadata and future operator summaries only. It does not change admission, routing, provider trust, memory, privacy, model lifecycle or domain-specific safety policies.

## Boundaries

- Every visible lifecycle state must be grounded in the relevant contract/evidence source.
- Consent, retention, revocation, deletion receipts, provider trust and evidence maturity remain semantic states; no state is inferred from a color.
- Specialist adapters retain their domain status meaning, including audio/device/security constraints.
- Near-neutral colors have undefined OKLCH hue; hue metrics are skipped for them.
- IVHS Triad 22 remains additive and is not changed by this adapter.
- No shell archetype, glass material or graphical interface is claimed to be implemented in SAM by this contract.

The machine-readable contract is [kaskad-chromatic-adapter.v1.json](../contracts/kaskad-chromatic-adapter.v1.json). Equations remain owned by Kaskad; SAM owns only the control-plane boundary and data provenance rules.
