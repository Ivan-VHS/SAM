# SAM — IVHS Experience Profile

**Product role:** safe auto-merge policy, repository fleet governance and merge-queue control plane.  
**Shared authority:** [IVHS Design System 2027](https://github.com/Ivan-VHS/Reaper/blob/chore/ivhs-experience-system-2026-12/docs/IVHS_DESIGN_SYSTEM_2027.md).

## Experience direction

**Merge Operations Console.** Present fleet state as an evidence-led operations interface: dense, calm, filterable and unambiguous. The user should understand what can merge, what is blocked and exactly which condition is missing.

## Local rules

- Keep open, draft, pending, blocked, eligible, queued and merged as distinct states with explicit labels.
- Use yellow for active selection, the primary request action and operator attention—not as a synonym for success.
- Review approvals, resolved threads, required checks, exact head SHA, branch protection and opt-in remain separate visible facts.
- Unknown, missing or stale data must fail closed and be shown as unknown/blocked, never silently treated as success.
- Keep audit history, idempotency keys and action source visible where relevant.
- Destructive/irreversible queue or repository changes require explicit scope and confirmation.

## Primary composition

Repository fleet navigation, a main queue/eligibility table, and a contextual policy/evidence inspector. Filters and bulk actions must show their scope and affected repository count before execution.

## Do not

Do not hide a failed gate behind a single green badge, request immediate merges where policy requires auto-merge, or imply that UI eligibility bypasses GitHub's repository rules.
