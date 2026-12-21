# SAM — ADP repository boundary

**Canonical domain:** automated GitHub pull-request eligibility, speculative queue planning and fleet auto-merge requests.

## Owns
- SAM's merge eligibility contract and language-adapter conformance cases.
- Speculative queue/batch planning and idempotent merge-attempt records.
- The GitHub/Bash adapter that requests GitHub auto-merge after all gates pass.

## Does not own
- General CI, release, test or branch policies for peer repositories.
- Immediate merge, bypass merge or force-push behavior.
- Reaper syntax/semantics (Reaper).
- Peer product source code, domain automation or language implementations.

## Permitted collaboration
- Consume the pinned Reaper language/runtime semantics and SAM-owned `merge_queue_policy.rpr`.
- Inspect only repositories explicitly listed in SAM's allow-list.
- Produce immutable merge-attempt receipts and status evidence.

## Prohibitions
- Never bypass checks, approvals, review-thread resolution or repository rules.
- Never issue an immediate merge command from the fleet adapter.
- Do not embed a second auto-merge controller in peer repositories.
- Do not make SAM a universal workflow/orchestration engine.

**Default:** SAM is the sole automated fleet auto-merge controller; GitHub remains the final merge authority.

Canonical policy: https://github.com/Ivan-VHS/Reaper/blob/main/docs/ADAPTIVE_DISTILLATION_AND_DOMAIN_OWNERSHIP_V1.md
