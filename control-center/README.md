# SAM GitHub Control Center

SAM is operated as one application with a single control surface. The Control Center is the user interface; the existing policy engine, queue planner, audit tools and GitHub actuator remain internal components.

## Start locally

Requirements:
- Python 3.10 or newer.
- GitHub CLI (gh) installed and authenticated.
- Bash and jq for the policy-controlled fleet Auto-Merge command (the read-only pages work without them).
- Access in GitHub to the repositories enabled in .github/federation-repos.json.
- actions:write permission is needed only for the repeat-failed-jobs action.
- The account needs the repository permissions required by the existing auto-merge policy to request Auto-Merge.

Authenticate once:

~~~sh
gh auth login
~~~

Start the application from the SAM repository root:

~~~sh
python control-center/server.py
~~~

Or use the Make target:

~~~sh
make sam-app
~~~

Open the local address printed by the server (default http://127.0.0.1:4173). Stop the server with Ctrl+C.

## One application, one policy

The Control Center groups daily GitHub work into one workspace:

- **Overview:** portfolio summary, repository access, open PRs and recent CI.
- **Repositories:** one allow-listed inventory with branch and delivery signals.
- **Pull Requests:** open changes across the configured fleet.
- **CI / Actions:** recent workflow runs and a guarded retry of failed jobs.
- **Issues:** open issues from the configured repositories.
- **Releases:** published releases and tags.
- **Automation:** queue dry-run and explicit Auto-Merge request.
- **Governance:** documentation, accounting, quality and access-control standards.
- **System:** local API and GitHub CLI connection status.

samctl remains the command-line interface. Reaper remains the canonical readable policy contract; contracts/merge_gate.v1.json is the machine-readable contract. The Go queue coordinator, Rust affected-change graph, SQL ledger and other language conformance implementations remain internal modules. The GitHub actuator remains the only production path for Auto-Merge requests.

## Security boundary

- The local API binds to 127.0.0.1 only. It does not expose a remote web server.
- The browser never receives a GitHub token. All authenticated calls run through the local GitHub CLI session.
- Every repository operation is constrained by the explicit enabled repository allow-list.
- Mutating requests require a same-origin browser request, a custom action header and explicit confirmation.
- Auto-Merge requests run through samctl and the existing fleet adapter. The adapter re-reads the PR identity and current head, checks independent approval, resolved review threads, required checks, labels, same-repository policy and mergeability before requesting GitHub Auto-Merge.
- SAM never performs an immediate merge, disables branch protection, fabricates an approval, force-pushes, or deletes a branch.
- Workflow retry is limited to completed runs with a failure or timed_out conclusion and requests a retry of failed jobs only.
- Unknown repository access or unavailable GitHub evidence is shown as an error, not as a success.

The local browser application is intended for the authenticated workstation. A hosted multi-user deployment requires a separate reviewed GitHub App/OAuth service, server-side credential storage, user authorization and audit model; do not expose this local server to the network.

## Checks

Run the local Control Center checks:

~~~sh
make test-control-center
~~~

Validate the catalogue contract:

~~~sh
python control-center/validate.py
~~~

## Scope of this increment

This increment connects the single UI to live GitHub inventory, PR, Actions, issue and release reads, plus two guarded operational actions. It does not yet replace every CLI capability, supply full-time financial accounting, modify branch-protection settings, or implement unattended review approval. Those capabilities must be added behind the same policy and audit boundaries rather than creating parallel applications or controllers.


## Full operational workspace

The same application exposes these additional workflows:

- **Branches:** list up to the first 100 branches, inspect protected/default status, compare two refs, create a branch from an existing branch, and delete only unprotected non-default branches.
- **Reviews:** inspect submitted reviews and inline comments, submit an explicit APPROVE, COMMENT, or REQUEST_CHANGES review anchored to the current head SHA, and request individual/team reviewers. An author cannot approve their own PR.
- **Workflows:** inspect workflow state, dispatch only active workflows that declare workflow_dispatch on the selected branch, enable/disable workflows, cancel queued/running runs and retry failed jobs from completed failed runs. Workflows named in the Auto-Merge required-check policy cannot be disabled from SAM.
- **Access:** list collaborators, inspect current-user repository permissions, view default-branch protection/rulesets, invite or change collaborator roles (pull, triage, push, maintain) and revoke collaborator access. SAM never grants admin, removes the repository owner, or removes the currently authenticated operator. Branch-protection/ruleset editing remains in GitHub's settings UI so SAM cannot accidentally weaken repository protection.
- **Documentation:** browse Markdown files under docs/ and root README*.md, read content, and prepare changes in a new sam/docs/* branch with a pull request. The default branch is not edited directly.
- **Audit:** run the existing read-only local fleet hygiene audit and inspect local action receipts.
- **Resource accounting:** measure repository size, current open PR counts, the latest 20 workflow runs per repository, workflow wall-clock time and the first page of non-expired artifact storage.

## Measurement and completeness

Resource values are observed GitHub/API or local-clone measurements. The latest-20 workflow sample is not a lifetime total. Workflow wall-clock duration is not billed runner time; artifact size is a first-page sample. SAM does not infer actual financial charges from these values.

The local fleet hygiene report inspects only clones found below the configured local repository root. A missing clone is reported as not-cloned, never as an empty repository. Stale local branches and large objects are review candidates; this audit is read-only and does not clean or rewrite them.

Branch, review, access, workflow and documentation mutations require a same-origin local request and explicit confirmation in the UI. Successful mutations create a local SQLite receipt in the SAM state directory (default: ~/.local/state/sam/control-center.sqlite3). The receipt omits credential material and does not replace GitHub's server-side audit log.

## Permissions and supported boundaries

The GitHub token used by gh auth login must have repository access for every enabled fleet target. Depending on the operation, GitHub may additionally require:
- Contents write and pull-request write for creating documentation branches and PRs.
- Workflows write for dispatch, enable/disable, cancellation and retry.
- Pull-request write for reviews and reviewer requests.
- Repository administration permission for collaborator management and branch-protection visibility.

If the current credential lacks a permission, SAM reports the GitHub denial instead of treating the action as successful. Branch protection and ruleset changes, repository deletion/transfer, secret management, billing changes and organization-level membership administration are intentionally not exposed by this local Control Center increment. Use the corresponding GitHub administrative interface and its review/audit process for those high-impact operations.


Issue, pull-request and release lifecycle controls are also available:
- Create and update Issues, replace label/assignee sets, open/close issues and comment on open issues or PRs.
- Update PR title, description, base branch and open/closed state; convert open PRs to Draft or Ready for review.
- Prepare new releases as drafts, then publish a draft through a separate confirmation. SAM does not delete releases or rewrite published release history.
- Review and issue changes are attributed to the current GitHub CLI identity. GitHub remains the final authority for permission and state validation.


The complete supported-operation inventory and explicit administrative exclusions are maintained in [OPERATIONS_MATRIX.md](OPERATIONS_MATRIX.md). Treat that matrix as the canonical feature/permission boundary for this application.

Workflow definitions can also be loaded into the Workflows editor and changed through a new Draft Pull Request. SAM does not write workflow YAML directly to the default branch or execute the edited version before the normal review/merge process.
