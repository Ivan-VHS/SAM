# SAM GitHub Studio Pro — Reaper integration

**Status:** Reaper policy/catalog contract v1  
**Source:** user-supplied GitHub Studio Pro interactive stand (34 actions, 7 categories)  
**Implementation:** `dashboard/github_studio_pro.rpr`

## What is included

The source's seven categories and all 34 action slots are represented in their original category order. Destructive and local-worktree actions are classified as blocked or unsupported; write actions outside SAM's single actuator are represented as proposals rather than executed.

| Category | Actions |
|---|---:|
| Repository and branches | 7 |
| Commits and history | 6 |
| Remote repository | 4 |
| Stash and diff | 4 |
| Pull requests and code review | 5 |
| CI/CD, Actions and Issues | 5 |
| Settings and utilities | 3 |
| **Total** | **34** |

Each catalog entry declares an action ID, category, capability name, effect class, enabled flag and boundary note. The Reaper module validates category counts, action record shape and unique action IDs.

## Effect classes

- **read** — a host adapter may issue a read-only GitHub query after checking the exact named capability.
- **plan** — produces a local/advisory plan; it does not mutate GitHub.
- **request** — only the original Squash & Merge slot, now identified as `pr.squash_merge`, is adapted to a gated auto-merge request. It must pass the existing `dashboard/experience_shell.rpr` confirmation flow and `policy/reaper_merge_application.rpr` canonical eligibility gate.
- **blocked** — forbidden by SAM's product boundary, including branch deletion, direct branch merges, synthetic reviews, release publication and secret management.
- **unsupported** — requires a local Git working-tree adapter that this SAM control plane does not own (local commit rewrite, pull, push and stash).

The original browser stand simulated several commands by editing an in-memory example state. Those simulations are not treated as successful repository operations in SAM. The source's Squash & Merge control is deliberately reinterpreted as a GitHub auto-merge request, never an immediate merge.

## Auto-merge boundary

The Reaper module is deterministic policy code. It does not perform network, filesystem, Git, GitHub or credential operations. It returns an eligibility result for the existing SAM GitHub auto-merge actuator only.

Before the host adapter can submit an auto-merge request, the caller must supply:
1. the exact `sam.automerge.request` capability;
2. explicit user confirmation;
3. proof that the repository is on SAM's configured allow-list;
4. a bounded idempotency key;
5. a pull-request record evaluated by the existing Reaper merge policy.

Missing, malformed, stale, pending, failed or ambiguous check/review evidence is denied by the canonical policy. SAM must never replace the auto-merge request with an immediate merge, force-push, review/check bypass or branch deletion. GitHub performs the eventual merge under repository rules.

## Integration points

- `dashboard/experience_shell.rpr` — existing UI and request-confirmation policy.
- `policy/reaper_merge_application.rpr` — canonical merge-eligibility decision.
- `scripts/fleet_automerge.sh` — existing host-side fleet adapter.
- `tests/github_studio_pro.rpr` — catalog, capability, denial and eligibility conformance checks.

The Reaper contract is not a new production actuator. Host operations remain owned by SAM's existing GitHub adapter.
