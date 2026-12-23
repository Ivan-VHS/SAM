# SAM GitHub Workbench — Reaper modules v1

The GitHub Workbench adds a deterministic idea catalogue and an isolated-worktree planning contract to SAM. Both are written in canonical Reaper source (.rpr).

## Idea matrix

The original catalogue has been expanded to:

| Axis | Values |
|---|---:|
| Triggers | 12 |
| Actions | 24 |
| Domains | 24 |
| Output surfaces | 9 |
| **Unique combinations** | **62,208** |

The module stores only its four small axes. It does not build, shuffle or retain the full Cartesian product. A seeded affine permutation chooses a start and a stride coprime to the total count, giving a reproducible traversal that visits every tuple exactly once for a fixed seed.

Canonical idea identifiers are derived from the tuple index and therefore do not change when the sampling seed changes.

### Public operations

- wm_total_ideas() — exact catalogue cardinality.
- wm_idea_at(index) — construct a canonical tuple by index.
- wm_page(cursor, page_size, seed) — return one bounded unfiltered page.
- wm_filtered_page(cursor, page_size, seed, filters, scan_budget) — return a filtered page and continuation cursor.
- wm_export_page(page, "jsonl", false) — serialize a page as JSON Lines.
- wm_export_page(page, "csv", true) — serialize a page as CSV with a header.
- wm_manifest() — expose schema, axis sizes and resource limits.

A page is capped at 256 ideas. Each filtered call examines no more than 2,048 permutation positions. The returned cursor counts examined positions, not just matched rows; sparse filters can therefore continue without silently skipping candidates. Use the same seed and cursor to reproduce the same page.

JSONL and CSV functions return text only. They do not open files or write to the repository. A caller can append returned page text to an explicitly selected output stream only after a trusted host grants filesystem write access to that destination.

## Git worktree planner

The worktree module validates a request and produces a structured execution plan. Its intended sequence is:

1. Verify that the requested ref resolves to a commit.
2. Ensure that the caller-selected worktree base directory exists, creating it only through the trusted filesystem adapter.
3. Confirm that the generated worktree path does not already exist.
4. Create a detached worktree with git worktree add --detach.
5. Capture the initial status and diff statistics.
6. Run the approved check command as an argument vector with a bounded timeout.
7. Capture status and diff statistics again after the check.
8. Remove only the exact worktree path owned by the current job.
9. Prune worktree metadata only after successful removal.

Commands are arrays, never shell command strings. The request validates job IDs, refs, paths, argument sizes and timeouts. The command vector is bounded to 64 arguments; each argument is bounded to 4,096 characters. Check timeouts are limited to 300 seconds and expected output capture is bounded to 1 MiB per stream.

The cleanup step runs after successful worktree creation even when the check command fails or times out. Pruning is conditional on successful removal. The cleanup policy deliberately improves on an unrestricted recursive-delete fallback: there is no recursive-delete fallback. A host must canonicalize the repository, base directory and worktree path; reject symlink escapes; verify that the current job created the exact generated path; and preserve the path with a cleanup error if Git removal fails. Force removal is only permitted for that verified, current-job-owned worktree.

The executable-name allow-list is an initial routing guard, not proof that a command is harmless. The trusted host must separately approve the complete executable-and-arguments vector. The host must also use an isolated user/Git configuration, disable credential helpers, enforce the network-deny policy, and admit only approved Git filter behavior before checking out a repository. In particular, interpreters and shell launchers are rejected by the source contract.

## Execution boundary

The Reaper module is a planner, not a process executor. It does not call Git, spawn the supplied check command, access the network or mutate a repository.

Actual execution requires a trusted ReaperSystemHost adapter that independently verifies process.control, process.inspect, fs.read and fs.write grants; explicit user confirmation; approval of the full custom check command; canonical path and symlink checks; current-job path ownership; timeout enforcement; and bounded output capture. A boolean supplied by an untrusted request is not a host capability grant.

This distinction is intentional. Reaper's SystemHost ABI defines process operations, but that ABI alone does not imply a general source-level process-spawn binding. This change adds the portable Reaper policy/planning layer and executable conformance fixtures; it does not claim that a production Git executor has been implemented.

## Verification

Run the following from the SAM checkout after the pinned Reaper reference package is installed:

~~~sh
make test-reaper-workbench
~~~

The target statically checks both modules and fixtures, then executes deterministic tests for catalogue cardinality, paging, repeatability, filtering, JSONL/CSV output, request validation, command admission, capability gating and owned-worktree cleanup rules.
