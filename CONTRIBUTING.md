# Contributing to SAM

Keep contributions small, reviewable and consistent with the repository's policy and adapter boundaries.

## Before changing files

1. Read [README](README.md), [documentation index](docs/README.md) and [repository structure profile](docs/REPOSITORY_STRUCTURE_PROFILE.md).
2. Locate the canonical Reaper policy and machine-readable merge contract before adding or changing an adapter.
3. Identify affected Makefile targets, conformance tests, schemas, workflows and downstream consumers.
4. Keep generated files, local configuration and secrets out of commits.

## Branches and pull requests

Use a short-lived branch such as feature/..., fix/..., docs/..., refactor/... or chore/.... Open a pull request against main. Describe scope, paths, compatibility impact and verification. Keep policy changes separate from adapter refactors.

## Moving files

Use git mv. Update imports, Makefile targets, tests, contract references, docs and GitHub Actions paths in the same reviewed migration. Never create a second remote-effect adapter as a convenience copy.

## Verification

Run the relevant local checks from the README and the repository's conformance workflows. For structure changes run:

~~~sh
bash tools/verify_repository_structure.sh
~~~

A clean clone must have all required tracked inputs. Do not claim parity without tests for the affected language adapters.

## Commit messages

Use Conventional Commit prefixes where practical: feat, fix, docs, refactor, test, build, ci and chore.
