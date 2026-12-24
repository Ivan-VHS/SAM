# SAM GitHub Control Center

SAM is operated as one application with a single control surface. The Control Center is the user interface; the existing policy engine, queue planner, audit tools and GitHub actuator remain internal components.

## Start locally

Requirements:
- Python 3.10 or newer.
- GitHub CLI (gh) installed and authenticated.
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
