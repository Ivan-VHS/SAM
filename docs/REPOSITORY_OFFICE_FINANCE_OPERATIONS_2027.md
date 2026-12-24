# Repository Office & Financial Operations Standard 2027

**Status:** operating standard and implementation map. This document defines controls and target workflows; it is not evidence that every proposed automation, register or integration is already implemented.  
**Applies to:** SAM and repositories explicitly admitted through the SAM fleet allow-list.  
**Authority:** this standard complements the canonical merge-gate contract. It does not replace `contracts/merge_gate.v1.json`, `policy/merge_queue_policy.rpr`, adapter conformance tests or GitHub repository rules.

## 1. Purpose

Treat each software repository as a controlled operating unit with the same disciplines used in a well-run records office, accounting function, internal-control office and logistics operation:

- every request and material change has an identifiable record;
- each file, policy and release has a canonical location and accountable owner;
- approvals are separate from preparation and execution;
- changes and their evidence can be reconciled;
- resource consumption is measured rather than guessed;
- archives preserve provenance and can be restored;
- automated agents prepare, classify and verify work, but do not invent authority or bypass control gates.

The goal is not to reproduce a company's HR or accounting department inside GitHub. The goal is to translate the useful controls of those professions into versioned records, machine-checkable contracts, CI checks, permission boundaries and audit evidence.

## 2. 2027 labour-market context

The World Economic Forum published *The Future of Jobs Report 2027* on 3 December 2026. Its survey covered more than 1,500 employers, over 24 million workers, 28 industries and 55 economies. It is an employer-expectations study for 2027–2032, not a guaranteed forecast for any one employer or repository.

Relevant signals:

- Employers expect about 40% of workers' core skills to change over the 2027–2032 period.
- AI literacy and the practical application of AI, automation and data are the top two core skills identified for 2027 in the report.
- Employers expect clerical and administrative work, including data-entry, bookkeeping/payroll and records-heavy tasks, to face displacement pressure from technology.
- Process automation and security-related roles are among the roles expected to grow.
- Analytical thinking, adaptability, collaboration, creativity and lifelong learning remain important alongside technical skills.

**Repository implication:** do not automate clerical work by merely reproducing manual forms in another interface. Build traceable intake, validated structured data, controlled workflow, automated reconciliation, security controls and exception handling. Move human effort toward judgement, investigation, ownership and independent review.

Sources: [WEF — The Future of Jobs Report 2027](https://www.weforum.org/publications/the-future-of-jobs-report-2027) · [WEF — Skills outlook](https://www.weforum.org/publications/the-future-of-jobs-report-2027/3-skills-outlook) · [WEF — Workforce strategies outlook](https://www.weforum.org/publications/the-future-of-jobs-report-2027/5-workforce-strategies-outlook).

## 3. Normalized profession families and repository equivalents

The supplied profession lists contain repeated titles, overlapping duties and historical occupations. Normalize them by function rather than creating one software role for every job title.

| Profession family represented in the source lists | Repository responsibility | Records and controls |
|---|---|---|
| Document managers, records officers, archivists, document registrars, EDO/ECM operators, technical-documentation editors, indexers and cataloguers | **Records steward** | Canonical path, stable identifier where needed, revision, owner, source, schema, link integrity, provenance and retention status |
| Secretaries, office managers, administrators, assistants, receptionists, dispatchers, coordinators, stenographers and protocol officers | **Workflow coordinator** | Intake queue, issue/PR templates, decision minutes, due dates, ownership, hand-offs and status reconciliation |
| HR administrators, personnel-record specialists, timekeepers, payroll coordinators, onboarding coordinators and occupational-safety document officers | **Access and contributor coordinator** | Contributor onboarding/offboarding, team membership, role assignment, review coverage and periodic access review; no personal HR dossiers in Git |
| Bookkeepers, primary-document accountants, payroll accountants, cashiers, bank operators, stock/fixed-asset accountants and reconciliation specialists | **Change and transaction controller** | Request/attempt receipts, idempotency, status transitions, reconciliation, immutable evidence references and exception records |
| Financial controllers, budget planners, treasurers, cost accountants, junior analysts, tax/reporting specialists and actuaries | **Resource and cost controller** | Measured CI minutes, runner usage, storage, artifact volume, model/API usage, budgets, thresholds, variances and period reports |
| Auditors, inspectors, reviewers, inventory controllers and internal-control specialists | **Independent assurance reviewer** | Independent review, sampling, evidence completeness, policy parity, exception expiry and release-gate verification |
| Contract administrators, legal assistants, procurement/tender specialists, customs/foreign-trade document specialists, insurance administrators and compliance officers | **Dependency and integration steward** | Third-party source, version, license, owner, security status, contract/renewal date and approval evidence |
| Warehouse, stock, logistics, ERP/SAP/Oracle, transport, marketplace, billing and utility-accounting specialists | **Artifact and delivery custodian** | Artifact manifest, source revision, build provenance, checksum, package inventory, release status and retention |
| KYC/AML document verifiers, data-governance specialists, medical-data archivists and data-quality analysts | **Identity, privacy and data-quality steward** | Least-privilege grants, data classification, schema validation, provenance, minimization, integrity checks and controlled deletion |
| AI, automation, process-mining and FinOps specialists | **Automation and AI-governance operator** | Approved triggers, dry-run, allow-listed actions, cost ceilings, output validation, model/prompt version and human escalation |

Historical roles such as scribe, clerk, bookkeeper, cashier, storekeeper, timekeeper and copyist are retained as useful design analogies: source-of-truth keeper, registrar, transaction recorder, receipt issuer, inventory custodian and chronology keeper. They are not new runtime dependencies or staffing requirements.

## 4. Responsibility model and separation of duties

Assign responsibilities to GitHub teams or repository roles, not to hard-coded personal names in policy files. A person may hold several operational responsibilities in a small project, but the same actor must not satisfy an independence requirement by reviewing their own work.

| Responsibility | Prepares or owns | Must not silently assume |
|---|---|---|
| Request initiator | Issue, change request or PR with purpose, scope and expected result | Approval of their own change |
| Records steward | Canonical path, metadata, links, revisions and archive references | Authority to change technical policy |
| Process owner | Requirements, acceptance criteria and domain correctness | Independent audit of their own delivery |
| Reviewer / approver | Independent review of the exact proposed revision | Approval of a different or stale head SHA |
| Control reviewer | Evidence, policy, security and compliance checks | Power to bypass missing or failed evidence |
| Release custodian | Version, artifact manifest, checksum and publication evidence | Unreviewed source changes |
| Repository administrator | Repository settings, teams and permission grants | Automatic code approval merely because of admin status |
| Auditor | Sampled, independent inspection and exception follow-up | Editing the evidence being audited |
| AI / automation assistant | Classification, summaries, drafts, comparisons and proposed actions | Final approval, permission expansion or unreviewed remote mutation |

Minimum rules:

1. A PR author cannot count as the independent approval required by policy.
2. Approval must refer to the exact current head SHA. A new commit invalidates evidence that no longer applies.
3. Missing, stale, pending, failed, cancelled, skipped or ambiguous checks fail closed.
4. GitHub permissions, branch protection, rulesets, merge methods and auto-merge are separate controls.
5. No AI-generated summary, classification or risk score is an approval.
6. No automation may infer a repository, branch, approver, financial limit or privileged action from untrusted PR text.
7. Repository administrators must not use administrative access as a substitute for independent review.

## 5. Canonical registers and sources of truth

Reuse existing authoritative records. Do not create parallel spreadsheets or duplicate ledgers for data already stored in a canonical contract or database.

| Register | Canonical source | Required discipline |
|---|---|---|
| Fleet / repository register | `.github/federation-repos.json` | Explicit allow-list, repository name, enabled state and admitted base branches |
| Merge policy register | `policy/merge_queue_policy.rpr` | One readable policy authority with a recorded policy version |
| Machine policy register | `contracts/merge_gate.v1.json` | Versioned fields, defaults, boundaries and shared conformance cases |
| Adapter and control register | Language adapters, workflows and conformance tests | Every implementation maps to the canonical decision; drift is a defect |
| Change-attempt ledger | SQL `merge_attempts` | Unique identity by repository, PR number and exact head SHA; explicit terminal result |
| Policy event audit | SQL `merge_policy_audit` | Actor, event type, policy version, structured details and timestamp |
| Documentation register | `docs/README.md` plus the canonical document paths | One canonical document per subject, working links, owner and review scope |
| Dependency / supplier register | Existing lockfiles and manifests; future SBOM output where configured | Source, exact version, license, integrity, owner and vulnerability disposition |
| Release / artifact inventory | Version tags, release workflow output and checksums where produced | Source commit, build environment, artifact name, hash and publication status |
| Exception register | A tracked issue or a future versioned register | Reason, affected control, owner, risk, compensating control, expiry and closure evidence |
| Resource / FinOps register | Measured CI, hosting, storage and model/provider usage sources | Period, repository, resource, units, cost source, budget, actual usage and variance |

The current SQL schema already provides `merge_attempts` and `merge_policy_audit`. Extend those records through versioned migrations only when a demonstrated requirement exists. Do not create a second merge-attempt table or claim that operational event records are statutory financial accounts.

## 6. Document and file-control procedure

Every new or materially changed file must pass the following controls:

1. **Intake:** state why the file exists and identify its owning subsystem.
2. **Classification:** identify it as source, policy, contract/schema, test/fixture, documentation, configuration, evidence or generated/release artifact.
3. **Canonical placement:** use the repository structure profile; do not keep competing copies in root, temporary folders and archive folders.
4. **Identity:** preserve stable filenames and identifiers where external links, tests or integrations depend on them. Use schema/version fields for machine contracts.
5. **Ownership:** make the responsible team discoverable through repository ownership conventions and documentation indexes.
6. **Validation:** check syntax, schema, path references, links, required metadata and relevant tests.
7. **Approval:** review the exact diff; policy and permission changes require their designated owners.
8. **Publication:** retain the commit SHA, CI result, review evidence and release reference.
9. **Archival:** keep superseded material only when it has historical, compatibility, legal or audit value; label it as superseded and link to the replacement.
10. **Retirement:** remove a file only through a reviewed change that checks references, generated copies, consumers, migration and recovery.

Use these lifecycle states consistently in documentation and operator reports:

`draft → submitted → registered → validated → reviewed → approved → auto-merge requested → merged → verified → archived`

Alternative terminal or holding states are `rejected`, `blocked`, `failed` and `exception`. A queued or requested auto-merge is not a completed merge. The final state must be checked against GitHub, not inferred from a local request.

## 7. Accounting discipline for repository changes

### 7.1 Operational ledger, not statutory accounting

A repository change is an operational transaction. Its minimum evidence chain is:

- request identity and purpose;
- repository and target branch;
- PR number and exact head SHA;
- initiating actor and process owner;
- policy version and required checks;
- independent approval and resolved-review state;
- auto-merge request receipt;
- final GitHub result, commit SHA and timestamp;
- linked CI logs, test evidence and release artifact where applicable.

The existing tuple `(repo_full_name, pull_request_number, head_sha)` is the idempotency identity for a merge attempt. Repeated delivery of the same event must not create a second logical merge operation. A new head SHA is a new revision and must be evaluated again.

Reconciliation must explain every open attempt as still pending, rejected, failed, merged or deliberately cancelled. No record may be silently dropped because a later event arrived.

### 7.2 Resource accounting and FinOps

Track resources only from measured sources:

- hosted runner minutes and CI job duration;
- storage and artifact retention volume;
- build/cache consumption where available;
- remote API and model usage where explicitly enabled;
- external service and integration charges where a verified billing export exists.

Each cost record should identify period, repository, resource/provider, units, rate source, currency, budget owner, budget limit, actual usage and variance. If the source does not provide a value, record it as unavailable; never estimate it and display the estimate as actual spend.

Budgets are guardrails, not permission to purchase. Exceeding a limit should stop or request review according to the approved policy; it must not trigger automatic subscription changes or unapproved spending.

### 7.3 Period close and reconciliation

A monthly operations close is recommended. It is a repository-health reconciliation, not a statutory accounting close. The report should reconcile:

- repository allow-list against accessible repositories;
- open PRs, queued attempts and terminal merge receipts;
- required checks and independent approvals;
- policy version across the canonical contract and adapters;
- unresolved exceptions and their expiry;
- active releases and retained artifacts;
- dependency/license/security exceptions;
- measured resource usage against approved budgets;
- access grants against the approved team/role model.

Every variance needs an owner, explanation, corrective action and due date. A dashboard total without source records is not audit evidence.

## 8. Contracts, procurement and supply-chain controls

Treat external dependencies, GitHub Apps, CI actions, package registries and hosted services as suppliers or contracted integrations.

For each material dependency or integration, record where available:

- canonical source and exact version or commit pin;
- license and distribution constraints;
- owning repository/team;
- purpose and data accessed;
- required permissions and secret scope;
- security/advisory status;
- update and end-of-life review;
- alternative or rollback path;
- approval and exception reference.

Prefer lockfiles, signed provenance, checksums and generated SBOMs where toolchains support them. A planned SBOM or supplier register must not be described as implemented until its workflow, outputs and verification are present.

## 9. Personnel, access and privacy controls

Use GitHub teams, repository permissions, CODEOWNERS or equivalent ownership controls for work assignment. Apply a joiner/mover/leaver procedure:

- grant only the repository and action permissions needed for the task;
- document the role and owner of every privileged automation identity;
- review access periodically and after material role changes;
- expire temporary grants and revoke credentials when no longer needed;
- separate bot credentials by purpose and rotate them through the approved secret store.

Do not put CVs, payroll data, identity documents, medical records, private correspondence, bank data, personal KYC/AML documents or secrets into ordinary Git history. The repository equivalent of KYC/AML is verifying the identity and authorization of a software actor and the scope of its grant, not collecting identity dossiers.

## 10. AI and workflow automation rules

AI and automation may:

- classify files and propose canonical destinations;
- detect duplicate documents, broken links, missing metadata and inconsistent versions;
- summarize PRs and produce draft change records;
- reconcile measured ledgers and highlight unexplained differences;
- identify stale dependencies, expired exceptions and missing evidence;
- suggest CI prioritization and cost optimizations.

AI and automation must not:

- fabricate accounting values, test results, approvals or audit evidence;
- silently rewrite canonical policy or archive history;
- approve the author's own changes or replace required human approval;
- change GitHub permissions, branch protection or repository allow-lists without a separate authorized operation;
- execute a privileged action because a model proposed it;
- send repository content to a remote provider without the configured data classification, consent and budget gate.

Generated material remains a proposal until validated against source files and accepted through the normal review path. Keep deterministic calculations and policy decisions in versioned code/contracts, not in unconstrained model output.

## 11. Automation roadmap and status vocabulary

The existing SAM operating model already defines the fleet allow-list, canonical merge policy, machine-readable merge gate, language conformance, a single remote auto-merge adapter and SQL merge/audit records. Those controls remain authoritative.

The following are **recommended next increments**, not claims of completed implementation:

| Priority | Increment | Acceptance evidence |
|---|---|---|
| P0 | Repository and documentation inventory | Generated path/owner index; missing-owner, broken-link and duplicate-canonical-file checks |
| P0 | Change-ledger reconciliation | Every merge attempt resolves to a current GitHub state and an evidence receipt |
| P1 | Exception and risk register | Stable ID, owner, severity, compensating control, expiry and automated overdue report |
| P1 | Permission and service-identity review | Read-only access snapshot, least-privilege diff, expiry and revocation evidence |
| P1 | Dependency / supplier register | Lockfile and license inventory, advisory status and reviewable upgrade PRs |
| P2 | Release and artifact inventory | Source SHA, workflow run, environment, artifact checksum and retention state |
| P2 | CI and AI FinOps reporting | Measured units and verified rate source, budgets, variance and threshold alerts |
| P2 | AI output and prompt governance | Versioned prompt/policy, data classification, output provenance, evaluation and human approval |

Use these labels in status reports:

- **Existing:** visible in the current source tree and supported by code or tests.
- **Configured:** an external setting or workflow exists; verify its live state before relying on it.
- **Standardized:** the procedure is documented, but automation may still be absent.
- **Proposed:** planned work with no implementation claim.
- **Verified:** the relevant test or live read-only inspection passed for the recorded revision/time.
- **Blocked / unknown:** required evidence is absent or ambiguous; do not promote it to success.

## 12. Portfolio rollout

SAM is the repository fleet control plane. It owns shared policy, repository admission, merge automation, cost/limit policy and portfolio-level evidence. Each product repository retains ownership of its source code, native builds, tests, release qualification, dependencies and domain-specific records.

Apply this standard repository by repository:

1. Confirm the repository is explicitly admitted to the SAM allow-list.
2. Identify its canonical documentation, policy, contract, test, build and release paths.
3. Assign process owners and independent reviewers through the repository's actual team/permission model.
4. Map existing records before introducing a new registry.
5. Add automated validation only after the data contract, failure behavior and owner are agreed.
6. Run the repository's own checks; do not treat SAM's fleet audit as a substitute for native project CI.
7. Report implementation state and evidence separately from roadmap status.

Do not bulk-move files, rewrite project histories or apply one repository's domain-specific rules to another project without a repository-specific migration plan.

## 13. Acceptance checklist

- [ ] One canonical policy source and one machine-readable contract remain authoritative.
- [ ] Repository targets come only from the explicit fleet allow-list.
- [ ] Every merge attempt is identified by repository, PR and exact head SHA.
- [ ] Missing or ambiguous evidence fails closed.
- [ ] Preparation, approval, execution and audit responsibilities are separated.
- [ ] Documentation has canonical paths, ownership and working links.
- [ ] Releases and artifacts can be traced to source revisions and checksums where produced.
- [ ] Resource usage and costs are based on measured provider data.
- [ ] Exceptions have owners, compensating controls and expiry.
- [ ] Secrets and personal HR/KYC/medical/financial records are excluded from ordinary repository history.
- [ ] AI-generated content remains reviewable and cannot grant itself authority.
- [ ] Existing features, configuration, standardized processes and proposals are reported as different states.
- [ ] Repository-specific builds, tests and release gates remain mandatory.

## 14. Source and maintenance

This standard is maintained alongside [Documentation Control](DOCUMENTATION_CONTROL.md), [Repository Structure Profile](REPOSITORY_STRUCTURE_PROFILE.md), [Repository Reorganization Plan](REPOSITORY_REORGANIZATION_PLAN.md), the [SAM README](../README.md) and the canonical policy/contract files.

Review it when the WEF labour-market evidence materially changes, when SAM's canonical policy/schema changes, or when a new operational register or automation is actually implemented. A review does not automatically authorize a policy or permission change.
