# SAM — Documentation Profile v1

> **Purpose:** make every SAM operator, API, policy and engineering document understandable on its own while retaining the exact GitHub permission, dry-run, evidence and mutation boundaries.
>
> **Role:** repository-specific editorial profile. The shared normative rules live in [Ivan-VHS Unified Documentation and Semantics Standard v1.3](https://github.com/Ivan-VHS/DAK/blob/docs/standalone-visual-documentation-v1/docs/UNIFIED_DOCUMENTATION_STANDARD.md).

## Reader context

SAM is a local ecosystem control center and a policy-first control plane for repository inspection and safe GitHub pull-request automation. Its local UI, CLI, repository inventory, policy evaluation and GitHub host integration are separate layers; a page must name the layer it governs.

## Facts every relevant page must keep explicit

- Distinguish local inspection, dry-run planning, approval, remote mutation and post-operation verification.
- For GitHub operations, identify the required permission, token scope, repository selector, API operation, expected response and failure handling.
- Never imply that a local report, proposed plan or policy evaluation changed a remote repository.
- Document protected operations, confirmation gates, merge conditions, branch/ruleset assumptions and merge-queue constraints precisely.
- State whether data remains local, is sent to GitHub, is persisted, or is held only for the current session. Never claim secret storage guarantees without implementation evidence.
- Distinguish the capability inventory/roadmap from features available in the current release.
- Preserve exact CLI commands, report schemas, status identifiers and audit receipt fields.

## Recommended visual treatment

| Document subject | Useful visual |
|---|---|
| Repository lifecycle | Inventory → inspect → policy check → dry run → approval → mutation → verify. |
| Permission model | Operation-to-permission matrix with least-privilege notes. |
| Merge policy | Decision table for reviews, checks, queue, conflicts and allowed merge methods. |
| Local UI | Screen/workspace map with data source and mutation boundary. |
| Audit evidence | Request / approval / response / receipt sequence. |

## Self-contained page pattern

1. At a glance: operator task, target, document role and whether it is read-only or mutating.
2. Preconditions: identity, repository access, scopes, branch and policy requirements.
3. Contract: request, response, side effects, rate limits and error behavior.
4. Workflow: inspect, review, approve, execute and verify.
5. Safety and recovery: stop conditions, idempotency, retries and rollback limitations.
6. Evidence: source, tests, CI and a reproducible receipt or report example.

## Acceptance

- [ ] Read-only, planning and mutating operations are visibly distinct.
- [ ] Required permissions and approval gates are stated before the command or API call.
- [ ] The page does not promise a remote effect without a returned success result and verification.
- [ ] Sensitive values are never printed in examples.
- [ ] Diagrams show actual boundaries and include denial/failure paths.
