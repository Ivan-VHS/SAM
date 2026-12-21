# Repository fleet compaction

SAM's fleet audit establishes measurements before any repository is changed. It is intentionally read-only: the report is evidence for review, not an automatic cleanup plan.

## Run the audit

Place local clones of the repositories listed in `.github/federation-repos.json` under one directory, using the repository name as each child directory:

```text
/work/Ivan-VHS/
  DAK/
  Kaskad/
  Kungen/
  MEMENTO/
  OPlague/
  Pytyliki/
  Reaper/
  SAM/
  VentuSample/
  Ynifed/
```

Run:

```sh
make fleet-audit
```

Or select the clone root and output format explicitly:

```sh
python tools/samctl.py fleet audit \
  --repos-root /work/Ivan-VHS \
  --format markdown \
  --output /tmp/ivan-vhs-fleet-audit.md
```

JSON output is suitable for later trend collection:

```sh
python tools/samctl.py fleet audit \
  --repos-root /work/Ivan-VHS \
  --format json \
  --output /tmp/ivan-vhs-fleet-audit.json
```

## What is measured

- **Repository inventory:** each enabled repository in the fleet allow-list, whether a local clone exists, and its current `HEAD` and working-tree state.
- **Git storage:** byte size of the Git common directory, including packfiles and refs; this is the local clone's measured storage, not GitHub's approximate repository `size` field.
- **Large historical objects:** Git blobs reachable from local refs at or above the configured threshold (`--large-object-mib`, default 10 MiB), with object IDs and known paths.
- **LFS:** pointer files visible in the current worktree and, when Git LFS is installed, the number of entries returned by `git lfs ls-files`.
- **Branches:** local branch age and upstream tracking. An old branch without an upstream is a review candidate only; the tool never deletes it and does not infer that it is abandoned.
- **Workflow hygiene:** workflow count and bytes, exact duplicate workflow contents, action/reusable-workflow references that are not pinned to a 40-character commit SHA, and workflows without explicit permissions, concurrency, or any job timeout.
- **Cross-repository duplication:** byte-identical workflow files shared between the locally inspected clones.

## Reading the report correctly

The report only measures clones found below `--repos-root`. A missing clone is marked `not-cloned`; it is not reported as an empty repository. LFS counts are different from Git blob counts. A pointer file in Git history does not mean the referenced LFS object is still available. Likewise, Git common-directory size is not the same as checked-out working-tree size or GitHub's displayed repository size.

Duplicate workflow files are candidates for extraction into a shared reusable workflow or composite action only after their triggers, permissions, secrets, platforms, inputs, and failure semantics have been compared. Similar names are not proof of equivalent behavior.

## Safe remediation sequence

1. Record the report and review the baseline with the maintainers.
2. Identify exact duplicate workflows and decide which contract is canonical. Keep project-specific build, hardware, and release gates in their owning repository.
3. Extract one shared concern at a time into a reusable workflow or composite action. Pin third-party actions and cross-repository reusable workflows to immutable commit SHAs.
4. Migrate a small consumer set, run its fresh pull-request checks, then expand the fleet.
5. Review large historical blobs and LFS objects with ownership, licensing, release, and backup context before considering `git-filter-repo` or any history rewrite.
6. Review branch candidates with their owners. Do not delete branches solely because they are old or untracked.
7. Verify branch rulesets and recovery procedures independently; a green workflow run is not a substitute for enforced required checks.

## Non-goals and safety boundary

The audit does not clone repositories, fetch remote refs, scan GitHub secrets, rewrite history, delete branches, run `git gc`, prune LFS objects, alter Git attributes, modify workflows, or change GitHub repository settings. It makes no claim that a repository has passed a remote Actions build. History rewriting and branch deletion remain separate, explicitly reviewed operations with backups and a recovery plan.
