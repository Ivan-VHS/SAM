# SAM GitHub Workbench

The GitHub Workbench is an executable analysis suite that complements SAM
Gatehouse. It does not replace the canonical merge policy or the single GitHub
auto-merge actuator.

## Runtime

- Python 3.11 or newer.
- Git for local repository snapshots, Git object access and metadata.
- GitHub CLI \`gh\`, authenticated against the target repository, for PR Intelligence.
- No third-party Python runtime packages are required.

Run from the SAM checkout:

\`\`\`sh
python tools/sam-workbench.py --help
python tools/sam-workbench.py pr --repo . --number 139 --format json
python tools/sam-workbench.py dependencies --repo . --format json
python tools/sam-workbench.py archaeology --repo . --format json
python tools/sam-workbench.py security --repo . --format json
python tools/sam-workbench.py files list --repo . --limit 100
python tools/sam-workbench.py files search --repo . --query "merge gate"
python tools/sam-workbench.py files show --repo . --path README.md
\`\`\`

## Git Blob objects

\`blob\` works with Git's immutable, content-addressed blob objects. A blob is
only raw bytes; a repository path, file mode, and directory placement belong to
a tree entry. Blob commands work against the local clone and support both
SHA-1 and SHA-256 repositories.

\`\`\`sh
# List blobs reachable from a commit/tree, optionally narrowed to a path prefix.
python tools/sam-workbench.py blob list --repo . --revision HEAD --prefix src/ --format json

# Inspect a full blob object ID (type and exact byte length).
python tools/sam-workbench.py blob info --repo . --sha <blob-sha>

# Store every source byte in the local .git object database without filters.
python tools/sam-workbench.py blob create --repo . --file assets/payload.bin

# Export the exact blob bytes; existing output is protected unless --force is used.
python tools/sam-workbench.py blob export --repo . --sha <blob-sha> --output ./payload.restored.bin

# Verify raw file bytes against the Git object ID (exit 1 on mismatch).
python tools/sam-workbench.py blob verify --repo . --sha <blob-sha> --file ./payload.restored.bin

# Compare two objects byte-for-byte (exit 1 when content differs).
python tools/sam-workbench.py blob compare --repo . --left <sha-a> --right <sha-b>
\`\`\`

Blob create uses \`git hash-object -w --no-filters\`: it writes an immutable object
into the local object database, but does not stage a path, create a tree or
commit, move a ref, push, or call GitHub. Export writes only the explicitly
requested local output file and verifies the bytes against the Git object ID
before publishing it atomically. Existing files are not overwritten unless
\`--force\` is supplied. Git object IDs must be complete and valid for the
repository's object format; non-blob objects are rejected. Sensitive local
input names require \`--include-sensitive\` for create/verify. Listing hides
sensitive paths by default. Binary data is never decoded as UTF-8 or passed
through Git clean/smudge filters.

Git blobs are immutable objects. There is intentionally no \`blob delete\`:
removal is a reachability/garbage-collection concern owned by Git, not a direct
mutation of a blob. Creating a blob does not make it part of a commit; a tree
and commit operation would be a separate, explicit workflow.

## Seven executable modules

| Module | Functionality | Side effects |
|---|---|---|
| PR Intelligence | Reads PR metadata, changed files, diff, reviews and CI summary through \`gh\`; produces deterministic risk score and review recommendations. | None. |
| Dependency Lab | Parses npm, Python, Cargo, Go and .NET manifests; checks lockfile presence, unbounded versions and duplicate declarations. | None; it does not upgrade packages. |
| Repository Archaeology | Counts tracked files/languages, maps top-level domains, extracts Python imports/cycles and computes recent Git change hotspots. | None. |
| Security Radar | Scans tracked files for common credential patterns and unsafe shell/workflow constructs. Reports path and line, never the matched secret value. | None; it does not quarantine, delete or block a process. |
| Release Train | Validates \`sam.release-train.v1\`, checks repository cleanliness and produces a deterministic topological release order. | Plan only; no tags, pushes, package publication or deployment. |
| GitHub File Manager | Lists, searches and previews files from a local GitHub clone. Sensitive paths are hidden by default, previews are redacted and path traversal is rejected. | Read-only. |
| Git Blob Object Manager | Lists tree-reachable blobs; inspects, creates, exports, verifies and compares raw Git blob objects. | Create writes only to the local \`.git/objects\`; export writes only the explicitly named local output. No refs, commits or remote writes. |

## Release manifest

Create a manifest inside the workspace, for example \`.sam/release-train.v1.json\`:

\`\`\`json
{
  "schema": "sam.release-train.v1",
  "repositories": [
    {"name": "core", "path": "core", "depends_on": []},
    {"name": "desktop", "path": "desktop", "depends_on": ["core"]},
    {"name": "game", "path": "game", "depends_on": ["core", "desktop"]}
  ]
}
\`\`\`

Then run:

\`\`\`sh
python tools/sam-workbench.py release-train --workspace . --manifest .sam/release-train.v1.json --format json
\`\`\`

The workspace is the parent directory containing the listed repository folders.
Each folder must be a Git working tree. A dirty working tree blocks that repository
from the proposed release order's ready state.

## Safety model

- Analysis operations are read-only. Blob creation adds an immutable object only
  to the local Git object database; blob export writes only the named local file.
- Shell commands use argument arrays, never shell string interpolation.
- GitHub PR reads use the authenticated \`gh\` CLI; no token is accepted as a CLI
  argument or written to a report.
- File previews reject path traversal and redact common secret formats by default.
  A sensitive path requires an explicit \`--include-sensitive\` acknowledgment.
- Blob input paths reject symlinks; raw bytes are hashed without Git filters.
  Export is atomic, refuses overwrite by default and verifies its output SHA.
- Security Radar reports locations and rule identifiers, not secret contents.
- Release Train is a planner only.
- No Workbench module calls \`gh pr merge\`, requests auto-merge, force-pushes,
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
