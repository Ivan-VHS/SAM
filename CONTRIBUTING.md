# Contributing

## Quick start
1. Read the root `README.md` and `GETTING_STARTED.md`.
2. Install only the toolchain and dependencies documented by this repository.
3. Run the repository's existing local checks before changing code; see its Makefile, CMake presets, package scripts or CI workflow.
4. Create a short-lived branch from `main`: `feat/*`, `fix/*`, `refactor/*`, `perf/*`, `docs/*`, `security/*` or `chore/*`.

## Change rules
- Keep each PR small, cohesive and independently testable.
- Use Conventional Commits, for example `fix(core): handle empty input`.
- Add or update regression tests for behavior changes and production defects.
- Update documentation, schemas and examples in the same PR as the behavior they describe.
- Never commit secrets, local `.env` files, editor state, build outputs or generated binaries.

## Pull requests
- Start with a Draft PR for work that spans multiple sessions.
- Complete the PR template with scope, verification, compatibility and risk notes.
- Link the relevant Issue or explain why an Issue is unnecessary.
- Resolve blocking review feedback and wait for required CI checks before merge.
- Prefer squash merging; do not force-push to protected branches.

## Local workflow
- Inspect `git status` and `git diff --check` before committing.
- Run the fastest relevant checks first, then the full test suite for affected components.
- Use the documented `lint`, `test`, `build` and `check` commands when available.
- Do not hide flaky failures by repeatedly rerunning CI; diagnose and fix their cause.

## CI and security
- Workflows must use least-privilege permissions, bounded timeouts, sensible concurrency and lockfile-aware caches.
- Pin third-party Actions to verified immutable SHAs where practical.
- Keep credentials in GitHub Secrets/Environments or use OIDC; never put them in source or logs.
- Do not weaken required checks to make a PR merge.
