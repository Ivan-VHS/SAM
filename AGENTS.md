# SAM repository instructions

SAM's exclusive product authority is automated GitHub pull-request eligibility, speculative merge-queue planning and fleet auto-merge requests. Follow `docs/REPOSITORY_BOUNDARIES_ADP_V1.md` and the [canonical ADP domain ownership policy](https://github.com/Ivan-VHS/Reaper/blob/adp/domain-boundaries-20261213/docs/ADAPTIVE_DISTILLATION_AND_DOMAIN_OWNERSHIP_V1.md).

- Keep merge eligibility policy, queue planning and merge-attempt records SAM-owned; Reaper owns language semantics, not SAM's product rules.
- The GitHub/Bash adapter may request auto-merge only after every SAM gate passes. Never use an immediate merge or bypass operation.
- Inspect only repositories explicitly listed in SAM's allow-list.
- Missing, pending, failed, cancelled, skipped or ambiguous review/check data means fail closed.
- Do not copy the fleet controller into peer repositories or make SAM a universal workflow engine.
- Preserve idempotency and source-attributed audit receipts.
