# SAM GitHub Workbench

The GitHub Workbench is an executable, read-only analysis suite that complements
SAM Gatehouse. It does not replace the canonical merge policy or the single
GitHub auto-merge actuator.

## Runtime

- Python 3.11 or newer.
- Git for local repository snapshots and metadata.
- GitHub CLI `gh`, authenticated against the target repository, for PR Intelligence.
- No third-party Python runtime packages are required.

Run from the SAM checkout:

```sh
python tools/sam-workbench.py --help
python tools/sam-workbench.py pr --repo . --number 139 --format json
python tools/sam-workbench.py dependencies --repo . --format json
python tools/sam-workbench.py archaeology --repo . --format json
python tools/sam-workbench.py security --repo . --format json
python tools/sam-workbench.py files list --repo . --limit 100
python tools/sam-workbench.py files search --repo . --query "merge gate"
python tools/sam-workbench.py files show --repo . --path README.md
```

## Six executable modules

| Module | Functionality | Side effects |
|---|---|---|
| PR Intelligence | Reads PR metadata, changed files, diff, reviews and CI summary through `gh`; produces deterministic risk score and review recommendations. | None. |
| Dependency Lab | Parses npm, Python, Cargo, Go and .NET manifests; checks lockfile presence, unbounded versions and duplicate declarations. | None; it does not upgrade packages. |
| Repository Archaeology | Counts tracked files/languages, maps top-level domains, extracts Python imports/cycles and computes recent Git change hotspots. | None. |
| Security Radar | Scans tracked files for common credential patterns and unsafe shell/workflow constructs. Reports path and line, never the matched secret value. | None; it does not quarantine, delete or block a process. |
| Release Train | Validates `sam.release-train.v1`, checks repository cleanliness and produces a deterministic topological release order. | Plan only; no tags, pushes, package publication or deployment. |
| GitHub File Manager | Lists, searches and previews files from a local GitHub clone. Sensitive paths are hidden by default, previews are redacted and path traversal is rejected. | None; no remote file mutation. |

## Release manifest

Create a manifest inside the workspace, for example `.sam/release-train.v1.json`:

```json
{
  "schema": "sam.release-train.v1",
  "repositories": [
    {"name": "core", "path": "core", "depends_on": []},
    {"name": "desktop", "path": "desktop", "depends_on": ["core"]},
    {"name": "game", "path": "game", "depends_on": ["core", "desktop"]}
  ]
}
```

Then run:

```sh
python tools/sam-workbench.py release-train --workspace . --manifest .sam/release-train.v1.json --format json
```

The workspace is the parent directory containing the listed repository folders.
Each folder must be a Git working tree. A dirty working tree blocks that repository
from the proposed release order's ready state.

## Safety model

- Local analysis is read-only.
- Shell commands use argument arrays, never shell string interpolation.
- GitHub PR reads use the authenticated `gh` CLI; no token is accepted as a CLI
  argument or written to a report.
- File previews reject path traversal and redact common secret formats by default.
  A sensitive path requires an explicit `--include-sensitive` acknowledgment.
- Security Radar reports locations and rule identifiers, not secret contents.
- Release Train is a planner only.
- No Workbench module calls `gh pr merge`, requests auto-merge, force-pushes,
  rewrites tags, changes branch protection or publishes a release.
- SAM Gatehouse and the existing GitHub Actuator remain the only merge-control
  authority.

## Current boundaries

Dependency Lab checks manifest and lockfile consistency; it does not query
registries for latest versions or make supply-chain safety claims. Repository
Archaeology's import graph currently models internal Python imports and should be
treated as a heuristic. Security Radar is a static pattern scanner, not a
replacement for CodeQL, secret scanning, dependency advisories or endpoint
protection. PR risk scores are explainable heuristics, not merge eligibility.
