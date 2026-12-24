# Repository Records Management and Operational Accounting

**Document ID:** IVHS-GOV-REC-001  
**Version:** 1.0.0  
**Status:** Proposed for review  
**Prepared:** 2026-12-24  
**Control plane:** `Ivan-VHS/SAM`  
**Scope:** `Ivan-VHS/Pytyliki`, `Ivan-VHS/Reaper`, `Ivan-VHS/OPlague`, `Ivan-VHS/VentuSample`, `Ivan-VHS/DAK`, `Ivan-VHS/Kaskad`, `Ivan-VHS/SAM`, `Ivan-VHS/Kungen`, `Ivan-VHS/Potreby`

## 1. Purpose and boundary

This regulation establishes one auditable operating record for requests, decisions, changes, work evidence, software assets, dependencies, releases, and engineering expenditure across the portfolio.

It supplements each repository's existing `CONTRIBUTING.md`, `.github/merge-policy.md`, auto-merge policy, CODEOWNERS, PR template, CI workflows, security policy, and project-specific release instructions. It does not replace them. A stricter local control remains in force.

This is **engineering operations accounting**, not statutory financial, tax, payroll, or corporate accounting. It must not be represented as a compliant general ledger or used as a substitute for the organization's legally required accounting system. Financial facts are recorded only when supported by invoices, provider statements, approved purchase records, or another primary source.

## 2. Core control principles

1. **One fact, one canonical record.** GitHub issues track requests and defects; ADRs track decisions; pull requests track proposed changes; commits identify source state; releases identify published versions and artifacts.
2. **Traceability end to end.** Every material delivery links request → decision (when needed) → PR → exact commit → checks → release/artifacts.
3. **Evidence before status.** Never mark a build, test, approval, expense, or release as complete without a verifiable record.
4. **No silent history edits.** Correct a record with a dated amendment and a link to the previous entry. Do not rewrite past decisions or erase failed evidence.
5. **Least privilege and separation of duties.** The author does not approve their own PR. Repository administration and ruleset bypass are not ordinary automation permissions.
6. **Preserve project identity.** Each repository keeps its own source layout, build commands, release model, and domain-specific templates.
7. **Automate repeatable controls.** Prefer CI-generated evidence and machine-readable manifests to manually copied status reports. Human review remains mandatory wherever the local policy requires it.

## 3. Record classes and identifiers

Use the native GitHub identifier as the primary key whenever one exists. Add a local identifier only for records that cannot be represented by a GitHub object.

| Record class | Canonical location | Primary identifier | Required links |
|---|---|---|---|
| Incoming request / defect | GitHub Issues | `owner/repo#number` | reporter, owner, acceptance criteria |
| Decision / exception | `docs/decisions/` or existing ADR location | `ADR-NNN` | issue, approver, date, superseded decision |
| Change / review | GitHub Pull Request | `owner/repo#number` | issue, source branch, exact head SHA, review, checks |
| Source delivery | Git history | full commit SHA | PR, parent SHA, author, timestamp |
| Release | GitHub Release / signed tag | project version + tag | source SHA, workflow run, release notes |
| Build artifact | release manifest | artifact name + SHA-256 | release, workflow run, target platform |
| Dependency / software asset | existing dependency manifests and SBOM | package + exact version | source, license, owner, review date |
| Engineering cost | approved cost record / provider statement | source document ID | repository, period, currency, approver |

Do not invent IDs, dates, reviewers, test outcomes, costs, signatures, or provenance. If a field is not known, mark it `unknown`, `not assessed`, or `not applicable` and assign an owner when the gap blocks release.

## 4. Intake and document control

Every non-trivial request must be recorded as an issue before implementation. The issue must contain:

- observed problem or desired outcome, separated from assumptions;
- repository and affected subsystem;
- requester and accountable maintainer;
- priority: P0, P1, P2, or P3;
- acceptance criteria and evidence needed to close it;
- dependencies, compatibility/security impact, and rollback considerations;
- target milestone or release, when one is genuinely committed.

Use the existing issue templates and labels. Do not create duplicate issues for the same work. Link duplicates to the canonical issue and preserve any unique evidence before closing the duplicate.

Controlled documents must show their owner, status (`CANONICAL`, `ACTIVE`, `DRAFT`, `SUPERSEDED`, or `ARCHIVE`), version/date of review, scope, and links to the governing implementation or decision. Translations follow the canonical source. A translation mismatch is a tracked documentation defect, not a second source of truth.

Generated output, vendor material, experiments, and archival records must be distinguishable from maintained source. Never classify files as duplicates only by similar names, and never delete records solely by age or file size.

## 5. Change and approval register

A change is accounted for only when the PR records:

- linked issue(s) or a documented reason why no issue is necessary;
- change class and affected components/contracts;
- summary of the actual change and explicit non-goals;
- risk, security, compatibility, migration, and rollback impact;
- commands actually run, exact results, and links to current-head CI checks;
- reviewer and approval state required by local policy;
- release-note impact and any asset/dependency/cost records affected.

One PR should represent one coherent, reviewable unit. Split independent changes. For duplicate or overlapping PRs, designate one canonical PR, compare exact diffs and commits, transfer unique work, link the superseded PR, and close it only after its useful content is preserved.

Never merge solely because a PR is old, has a label, or has auto-merge enabled. Verify the latest head SHA, current checks, review state, resolved conversations, mergeability, target branch, and local policy. A stale approval or a green run for an earlier SHA is not evidence for the current head.

The author must not approve their own PR. Do not fabricate an APPROVED review, bypass a required review, or merge while a required check is failing or missing. Where an independent reviewer is unavailable, record the exception and rely only on the compensating controls explicitly permitted by the repository's approved policy; do not silently waive controls.

## 6. Work and resource accounting

For every completed issue or material PR, record the actual deliverable and its source evidence. Where the project tracks effort, record actual time with the person or automation identity, date/period, and source evidence. Do not infer working hours from commit timestamps or present estimates as actuals.

For infrastructure or third-party expenditure, record:

- repository/project and cost category (CI runners, storage, hosting, license, service, hardware, or other);
- service period and transaction date;
- actual amount and ISO currency code;
- primary evidence reference (invoice, provider usage export, receipt, or approved purchase);
- budget/cost centre and approver, where applicable;
- payment/settlement state and any allocation method.

If the amount is estimated, mark it `ESTIMATE`, include the method and as-of date, and keep it separate from actual spend. Do not store payment-card data, credentials, bank account details, personal addresses, or unnecessary personal data in Git.

At month-end, reconcile recorded engineering costs against the source statements. Record missing evidence and unresolved differences as issues; do not silently force totals to match.

## 7. Software asset and dependency register

For every shipped or security-relevant dependency, record exact name/version, source, license, purpose, owning component, update mechanism, and last review. Preserve lockfiles and pin CI actions to immutable revisions where the local security policy requires it.

For each release, retain the SBOM or dependency inventory when the build system supports it. Record license exceptions and vulnerability decisions with an owner, justification, compensating controls, and review/expiry date. Unknown licenses or unverified provenance block distribution until resolved or explicitly excepted under the project's security policy.

## 8. Release and artifact accounting

A release record must contain:

| Field | Required value |
|---|---|
| Project version | Actual version/tag; preserve the project's established versioning scheme |
| Source | Full commit SHA and tag/ref |
| Build | Workflow name, run ID, runner/OS, compiler/toolchain and build configuration |
| Validation | Exact test/check results for the release SHA |
| Artifacts | Filename, platform/architecture, size, download URL |
| Integrity | SHA-256 per artifact; signature/provenance reference where available |
| Composition | SBOM/dependency and license report where supported |
| Publication | Release URL, publication time, release owner |
| Recovery | Known rollback/recovery procedure and compatibility notes |

Do not upload local or unverified binaries as official release assets. A build is not a release until its artifact is traceable to the source SHA and the required release checks have passed. Keep failed release attempts as failed records; a later successful attempt gets its own workflow run and evidence.

## 9. Repository and portfolio register

The portfolio register in `docs/governance/PORTFOLIO_REPOSITORY_REGISTER.v1.json` is the control-plane inventory. It records the observed repository identity, default branch, visibility, merge capability, active/disabled rulesets, and PR queue snapshot.

Repository purpose and technical commands remain defined by each repository's canonical README, project contract, build files, and CI workflows. Do not duplicate or guess project scope in the portfolio register.

The register is a dated snapshot, not a live dashboard. Refresh it after repository creation/retirement, default-branch or visibility changes, material merge-policy changes, and at least once per month. A count capped by an API page limit must be marked as a lower bound.

## 10. Review cadence and close-out

- **At intake:** classify, assign, define acceptance criteria, and link dependencies.
- **At every PR:** check evidence completeness, current-head CI, approval policy, duplicate work, and record links.
- **At every release:** reconcile version, source SHA, CI run, artifacts, checksums, SBOM/licenses, and release notes.
- **Weekly:** triage open issues/PRs, identify duplicates and blockers, and assign owners. Do not mass-close active work.
- **Monthly:** reconcile repository inventory, dependency/license state, release assets, and supported cost evidence.
- **After an incident:** preserve logs and failed evidence, write a post-incident record, assign corrective actions, and track their closure.

A record is closed only when its outcome is explicit: completed, rejected, deferred, superseded, or cancelled. The closing entry must link to the evidence and identify any remaining risk.

## 11. Exceptions, retention, and audit

An exception must be a dated issue or decision record with scope, reason, risk, approver, compensating control, and expiry/review date. An exception never grants a general bypass.

Retain source history, review decisions, release manifests, checksums, SBOMs, and incident evidence according to the organization's retention obligations and provider retention limits. Where GitHub or CI retention is insufficient, preserve an approved export in controlled storage and record its location. Do not put secrets or private user data into an audit trail.

An audit report must distinguish **verified fact**, **policy requirement**, **inference**, and **unverified item**. A published regulation or register does not, by itself, prove that a repository is compliant.

## 12. Immediate portfolio audit findings (2026-12-24)

The initial inventory is stored in the portfolio register. The following limitations must remain visible until resolved:

1. All nine observed repositories have `main` as default branch, are public and unarchived, have auto-merge enabled, and allow merge, rebase, and squash methods.
2. The current GitHub integration returned HTTP 403 (`Resource not accessible by integration`) for the branch-protection read. Therefore branch protection, required reviews, and required status checks are **not verified** by this audit. This is not proof that protection is absent.
3. The five active ruleset definitions inspected directly (Pytyliki, Reaper, OPlague, DAK, Potreby) contained a deletion-prevention rule. Those definitions alone do not prove required reviews or CI checks.
4. Several repositories retain disabled legacy rulesets. Do not re-enable or delete them until their conditions and overlap with active controls have been reviewed.
5. Repository auto-merge policies are not uniform. For example, the Pytyliki policy requires Copilot approval and sets `require_branch_protection=false`, while SAM requires human approval; a separate open SAM PR proposes a fail-closed branch-protection check. Reconcile policies per repository before widening unattended merge permissions.
6. Open PR counts are high in several repositories. The snapshot is not a stale-work determination. Preserve active PRs; deduplicate only after diff and dependency review.

## 13. Adoption checklist

- [ ] Confirm this document as the portfolio baseline.
- [ ] Give each repository a named accountable maintainer and backup.
- [ ] Verify branch protection and required checks using an authorized repository-administration connection.
- [ ] Reconcile each `.github/auto-merge-omega-policy.v1.json` with its actual CI and branch rules.
- [ ] Map existing issue/PR templates to the fields in Sections 4–5 without replacing project-specific evidence.
- [ ] Establish release/artifact manifests and SHA-256 publication for every repository that distributes binaries or packages.
- [ ] Reconcile the portfolio register monthly and record changes as PRs.

**Completion rule:** do not claim portfolio-wide compliance until the adoption checklist is evidenced repository by repository.
