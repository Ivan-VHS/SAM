# Repository guidance

- Follow [ARCHITECTURE.md](ARCHITECTURE.md) and the [Ivan-VHS local profile](docs/IVAN_VHS_SYSTEM_ARCHITECTURE_V1.md).
- Apply the [Ivan-VHS Naming Standard v1](https://github.com/Ivan-VHS/Reaper/blob/main/docs/IVAN_VHS_NAMING_STANDARD_V1.md). Preserve precise domain terminology and stable public contracts; do not rename for decoration.
- Keep merge eligibility, queue planning, idempotency and evidence receipts inside SAM.
- SAM may request the host platform's auto-merge mechanism; it must not perform a protected merge itself, bypass required reviews/checks, or treat a request as a completed merge.
- Changes to policy, adapters, queue state or host effects require focused tests and a deterministic dry-run path.
- A candidate peer integration is not a runtime dependency until its versioned contract and conformance checks are implemented.
