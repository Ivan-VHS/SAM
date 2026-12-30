# GitHub Repository Operating Standard

This policy applies to every branch, commit, pull request, workflow run and release in this repository.

## 1. Repository ownership and structure
- Keep domain boundaries explicit; place independently versioned or independently deployed components behind clear package and directory interfaces.
- Keep one authoritative entry point, test location, build command and developer setup path documented in the root README.
- Keep generated binaries, dumps, caches and large media out of Git history. Use Releases, an approved artifact store or Git LFS with documented size limits.
- Keep local, test, staging and production configuration separate. Commit only safe examples such as `.env.example`; local startup must not require production credentials.
- Assign ownership only to real maintainers in `.github/CODEOWNERS`. Do not invent teams or use placeholder identities.

## 2. Branches and commits
- Use short-lived branches from `main`: `feat/*`, `fix/*`, `refactor/*`, `perf/*`, `docs/*`, `security/*` and `chore/*`.
- Keep each change independently reviewable (normally 15–20 minutes). Rebase or update regularly; do not let feature branches live for weeks.
- Use atomic Conventional Commits, e.g. `feat(parser): add typed pattern matching`, `fix(ci): cache locked dependencies`.
- Keep `main` linear with squash or rebase merges. Never force-push protected branches. Delete merged topic branches automatically where repository settings permit.
- Before committing, inspect `git status` and `git diff --check`; never commit secrets, local environment files, IDE state or build output.

## 3. Pull requests and review
- Open a Draft PR early for work expected to span more than one work session. Keep the PR focused and link its Issue or decision record.
- Use the repository PR template: describe intent, scope, verification, compatibility/migration risks and evidence (logs, screenshots or benchmarks where applicable).
- Route review using CODEOWNERS. Separate blocking correctness/security concerns from optional style suggestions; formatters and linters own mechanical style.
- Merge only after required checks pass, blocking review threads are resolved and required approvals are present. Enable auto-merge only when the repository's required protections are configured.
- Do not approve your own PR. Where the repository has a single maintainer, keep independent review requirements realistic and do not create a self-blocking rule.

## 4. CI/CD and performance
- Run fast lint, format, type and focused unit checks before integration, end-to-end and packaging jobs.
- Use path filters for genuinely independent documentation-only or domain-only pipelines; do not skip checks required for shared contracts.
- Use shallow checkout by default (`fetch-depth: 1`); request full history only for a documented versioning, changelog, submodule or history-dependent task.
- Cache deterministic dependencies by lockfile and toolchain inputs. Verify cache hits; never treat a cache as an authoritative build artifact.
- Parallelize independent jobs with an explicit matrix limit. Cancel superseded PR/branch runs, but never cancel a production deployment or a release promotion in progress.
- Give every job a realistic `timeout-minutes`; move exhaustive matrices, load/performance tests and full compatibility sweeps to scheduled or manually dispatched workflows.
- Use explicit least-privilege workflow/job permissions. Pin third-party Actions to verified immutable commit SHAs where practical; review and update pins deliberately.
- Publish concise results and failure diagnostics to `GITHUB_STEP_SUMMARY`. Keep artifacts minimal and set a short retention period.
- Build release artifacts once, retain provenance/SBOM where appropriate, promote the same tested artifact between environments and maintain a tested rollback path.

## 5. Tests, dependencies and security
- Prefer deterministic unit tests; use local fixtures/emulators for external systems. Fix flaky tests at their source instead of normalizing blind reruns.
- Add a regression test for every production defect. Run database/schema migrations against both a clean database and representative existing data.
- Commit lockfiles for deployable applications and tools. Automate dependency updates, then run the full relevant test and security checks before merging.
- Scan changes for secrets, vulnerable dependencies and unsafe code. Never place credentials in source, examples, workflow logs or artifacts.
- Use OIDC or short-lived scoped credentials for cloud deployments. Protect staging/production environments with the strongest review and branch restrictions available.

## 6. Local developer workflow
- Provide one documented bootstrap command and stable `lint`, `test`, `build` and `check` entry points where the repository's toolchain supports them.
- Use local hooks for fast formatting, lint and secret checks; CI remains authoritative.
- Use `git worktree` for parallel fixes and `git stash` only with a descriptive message. Keep the main working tree clean.
- Reuse shared workflows/composite actions rather than copying large YAML blocks between repositories.

## 7. Incidents and continuous improvement
- Treat a failed `main` check as the highest-priority engineering repair; stop unrelated risky merges until the branch is green again.
- Record a regression test or automated guard for each significant incident.
- Review PR lead time, review latency, CI duration, flaky-test rate and main-branch failures monthly; remove the largest verified bottleneck first.
- Document architecture decisions in ADRs and keep setup, troubleshooting, release and rollback procedures beside the code.

## Enforcement note
This file defines the engineering policy. GitHub branch protections, rulesets, secret scanning, Dependabot alerts, environment approvals, required status checks and repository-level auto-delete settings are separate GitHub controls and must be verified in repository settings; a policy document alone does not enable them.
