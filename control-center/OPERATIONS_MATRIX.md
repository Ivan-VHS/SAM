# SAM Control Center — Operations Matrix

This document is the operational capability inventory for the single SAM GitHub Control Center. It distinguishes implemented behavior from GitHub-owned authority and from capabilities intentionally kept outside the local application.

## One application and one control plane

- One local Control Center UI and one local API.
- One authenticated GitHub CLI session; credentials never enter browser code.
- One explicit fleet allow-list in .github/federation-repos.json.
- One normative Reaper policy and machine-readable policy contract.
- One production Auto-Merge actuator. The UI never calls a second merge implementation.
- Every mutating UI action requires a same-origin request and explicit operator confirmation.
- Local receipts are stored outside the Git checkout at ~/.local/state/sam/control-center.sqlite3 by default.
- GitHub remains the authority for permissions, branch protection, workflow execution, review state and merge results.

## Capability matrix

| Domain | Read / inspect | Mutating operations | Guardrails |
|---|---|---|---|
| Repository fleet | Repository metadata, default branch, visibility, archive state, push time, open PR counts, latest sampled Actions runs | No repository creation, deletion, transfer or rename from this UI | Explicit enabled fleet allow-list; partial permissions are shown per repository |
| Branches | List the first page of branches, SHA, protected flag, compare refs and changed-file summary | Create from an existing branch; delete unprotected non-default branches that are not used by an open PR | Default and protected branches cannot be deleted; names are validated as Git refs |
| Pull Requests | List open PRs, author, title, state, draft state and update time | Edit title/body/base, open/close, convert to Draft or Ready | Base must exist; merged PR metadata is immutable here; no direct merge |
| Reviews | Review submissions, inline comments, first 100 inline review threads and resolution state | Submit COMMENT / APPROVE / REQUEST_CHANGES; request/remove reviewer requests; resolve/reopen an existing inline review thread | APPROVE is blocked for the PR author; submissions bind to the current head SHA; GitHub owns the final review state |
| Issues | List open Issues, labels, assignees and updated time | Create, edit title/body/state/labels/assignees, comment on open Issue or PR | PR numbers cannot be edited through the Issue update path; empty optional edit fields mean unchanged |
| GitHub Actions | Workflow catalog/state; latest 20 runs per repository; status, conclusion and recent run metadata | Edit existing or new workflow YAML through a Draft PR; dispatch active workflow_dispatch workflows; enable/disable; cancel queued/running runs; retry failed jobs from completed failed runs | YAML never writes directly to the default branch; required SAM workflows cannot be disabled; dispatch trigger and target branch are validated; retries only failed jobs |
| Releases | Published and draft release inventory, tag and timestamp | Create draft release; publish an existing draft release | Publishing is a separate confirmation; published release deletion/history rewrite is not exposed |
| Access governance | Collaborators/roles where GitHub permissions allow; current account permissions; default-branch protection and rulesets; direct settings links | Invite/update collaborator role up to Maintain; revoke collaborator access | No Admin grant; owner/current operator removal is blocked; branch protection/rulesets are read-only in SAM |
| Documentation | Markdown index under docs/ and root README files; file content and branch SHA | Change a Markdown document through a new sam/docs/* branch and Pull Request | Main is never edited directly; file paths, size and title are validated |
| Workflow / delivery | GitHub Actions workflow inventory and run status | Dispatch, toggle, cancel and retry operations above | All mutations require explicit confirmation; GitHub checks the caller's permissions |
| Merge automation | Fleet dry-run, PR eligibility output and current policy evidence | Request GitHub Auto-Merge through existing samctl and fleet adapter | No immediate merge, fabricated approval, branch-protection bypass or force-push; GitHub makes the final merge decision |
| Local audit | Existing read-only fleet hygiene report for local clones | Run audit and save local operation receipts | Missing local clones are reported as not cloned; audit does not clean, rewrite or delete refs/files |
| Resource accounting | GitHub repository size, open PR count, latest 20 Actions runs, sampled wall-clock durations and first-page artifact sizes | Refresh measurements | Workflow wall time is not billed runner time; artifact bytes are not full storage billing; SAM does not invent monetary spend |

## Data and pagination boundaries

- Branch lists, workflow lists, collaborator lists, rulesets, release lists and several GitHub collections are limited to the API page requested by this increment. The UI must not label those samples as exhaustive when a pagination signal is unavailable.
- Review threads are sampled to the first 100; the response exposes a truncation flag.
- Workflow run accounting samples the latest 20 runs per repository.
- Artifact count may reflect the GitHub API total count, while artifact bytes sum only the first returned page.
- Local hygiene metrics apply only to clones that exist beneath the configured local clone root. The audit is not a cloud-wide Git object scanner.
- A GitHub permission failure is reported as an error or partial-data marker; it is never converted into a success or zero-valued measurement.

## High-impact operations kept in GitHub administration

The local app deliberately does not expose:
- Branch-protection or repository-ruleset weakening or replacement.
- Organization membership, team administration, owner transfer or organization policy.
- Repository deletion, transfer, rename or visibility changes.
- Secrets, variables, deploy keys, signing keys or environment protection rules.
- GitHub billing, invoices, runner-minute purchases or actual monetary charge adjustments.
- Deletion of published releases, force-pushes, history rewrites, branch deletion for default/protected refs, or direct merge.

The UI links to the relevant GitHub settings where possible. Those actions require GitHub's administrative UI, its own authorization flow and the organization's review/audit process. This boundary keeps SAM from silently disabling the very controls that its merge gate relies on.

## Local setup and validation

~~~sh
gh auth login
make sam-app
make test-control-center
~~~

The application is served only from 127.0.0.1. A hosted, multi-user service requires a separately reviewed GitHub App/OAuth integration, server-side credential custody, user-level authorization, audit retention and deployment security; the local server must not be exposed to a network.
