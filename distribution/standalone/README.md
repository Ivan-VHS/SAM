# SAM Ecosystem App — portable distribution

SAM is distributed as one repository-control application with three bounded surfaces:

- **SAM** — repository workflow verification, fleet hygiene audit, pull-request queue policy and GitHub auto-merge requests through the existing fail-closed host adapter.
- **MEMENTO** — local-first state and recovery integration. The SAM-side Go ledger and SQL contract are included; actual payload bytes remain in a trusted local store.
- **Ynifed** — the documented normalized CLI task queue and atomic-output integration point.

The browser surfaces are included in the package. The operational integration is performed by the CLI and GitHub Actions, not by a static web page.

## Download

The portable release workflow builds two archives for each sam-v* release:

- SAM-<version>.zip
- SAM-<version>.tar.gz

The archive is generated from the exact Git commit, excludes .git history and includes the CLI, Control Center, queue-policy workbench, MEMENTO ledger surfaces, schemas, policies, installer and reusable workflow.

## Install SAM into another GitHub repository

Extract the archive, then run from the extracted SAM directory:

    python distribution/standalone/install.py --repo ../YourProject

The installer creates:

- .github/workflows/sam-ecosystem.yml — a workflow calling SAM's reusable contract workflow at an immutable commit SHA;
- .sam/modules.v1.json — module registrations for MEMENTO and Ynifed, both disabled until an explicitly reviewed host adapter is enabled.

To register only one module:

    python distribution/standalone/install.py --repo ../YourProject --modules memento
    python distribution/standalone/install.py --repo ../YourProject --modules ynifed

Existing files are never overwritten by default. Use --force only after reviewing the current files. Review and commit the generated files; the installer does not push to GitHub or change repository settings.

## Run SAM as one local application

From the extracted SAM directory, launch the app with:

    python sam_app.py

The launcher opens the Control Center at http://127.0.0.1:4170/ and serves the bundled local workbenches. It binds to loopback only; it cannot be exposed on a public network interface. Use --no-browser to print the URL without opening a browser tab.

## Run the local control surfaces

From the extracted SAM directory:

    python tools/samctl.py --help
    python tools/samctl.py doctor --repo .
    python tools/samctl.py fleet list
    python tools/samctl.py fleet dry-run

Open the local queue-policy workbench:

    python -m http.server 4170 --directory ui

Then visit http://127.0.0.1:4170/. It evaluates local fixtures only; it does not display live GitHub data or perform merge operations.

Open the repository control catalog:

    python -m http.server 4171 --directory control-center

## MEMENTO and Ynifed integration boundaries

MEMENTO's SAM-side metadata ledger is implemented in cmd/mq-orchestrator/memory_ledger.go and sql/neuro_memory_schema.sql. It requires a trusted local consent verifier and local payload-storage adapter. Installing the GitHub workflow does not move memory content into GitHub.

Ynifed is recorded in SAM's ecosystem matrix as the normalized CLI task queue and atomic-output contract. The upstream Ivan-VHS/Ynifed repository was not available through the connected GitHub installation during this packaging pass, so its executable source is not copied or represented as bundled runtime. The registration is an adapter boundary; inspect and test the upstream implementation before enabling execution.

The MEMENTO upstream repository was likewise unavailable through the connected GitHub installation. No upstream source was copied. SAM's existing local-first ledger and integration notes are included with their existing provenance. The license of MEMENTO upstream code is marked as not assessed in SAM's provenance records; verify it before external redistribution.

## Security model

- The installed reusable workflow has contents: read and does not receive secrets.
- Module registrations are disabled by default.
- The installer creates local files only. It does not grant GitHub permissions, create credentials, enable auto-merge, or modify branch protection.
- Fleet auto-merge requests still require the configured allow-list, human approval on the current head, resolved review threads, complete successful checks, explicit opt-in and a final GitHub policy decision.
- Start with fleet dry-run. Use fleet request --confirm only after reviewing repository configuration and policy.
