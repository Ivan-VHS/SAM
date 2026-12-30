# SAM — search visibility, adoption, trust and growth

**Scope:** make the merge-control product discoverable, document safe operating boundaries and measure real maintainer adoption. This is not a claim of improved rankings, reduced incidents or commercial ROI.

## Product positioning
A policy-first control plane for safe GitHub pull-request auto-merge. SAM evaluates repository and PR eligibility, plans queue operations and requests auto-merge only when explicit conditions pass.

**Audience:** engineering leads, repository maintainers, release engineers and teams operating GitHub pull-request workflows.

**Search intent:** understand safe auto-merge policies, inspect merge eligibility, operate a merge queue, reduce manual PR handling and preserve auditable release gates.

**Topic cluster:** GitHub auto-merge automation; pull request merge queue; repository policy enforcement; release engineering; safe merge orchestration.

**Safety and trust guardrail:** Do not imply that SAM can bypass branch protection, reviews or required checks. State which actions are read-only, planned, queued or actually performed, and keep a human-auditable record of policy decisions.

## SEO and Google visibility
- Keep the README, product page, policy reference, operator guide and release notes consistent about required checks, branch protection, reviewer requirements, permissions and what SAM actually executes.
- Build task-oriented guides: inspect PR eligibility, understand a blocked merge, configure policy, evaluate queue order, handle stale heads, recover from a failed check and audit a completed merge.
- Use unique descriptive titles and summaries, semantic page structure, one main H1, accessible diagrams and meaningful alt text for actual UI captures.
- Add structured data only for facts displayed on the public page. Never publish fabricated incident reductions, customer counts, uptime, audit certification, testimonials or pricing.
- Leave canonical URLs and sitemap unconfigured until public domain and deployment path are verified; then connect Google Search Console and monitor search queries, impressions, clicks and CTR.
- Keep product copy precise about whether an action is a simulation, dry-run, queued request or completed GitHub operation.

## Bots and internal surfaces
Public documentation and release notes can be indexed. Internal GitHub dashboards, authorization views, private repository inventories, tokens, webhook payloads and execution receipts may include sensitive operational context and must not be public. Use authenticated access or page-level `noindex` for exposed internal views. `robots.txt` is not access control and does not guarantee de-indexing.

## AMP policy
AMP is unnecessary for a workflow control plane. Keep policy tables, interactive controls and live status surfaces on the canonical application. Consider AMP only for a standalone educational article if equivalent content and canonical linking can be maintained. AMP itself does not guarantee improved ranking.

## SERM — reliability and reputation
Treat public issues, release notes, policy examples and incident postmortems as the truth record. When an automation defect occurs, document affected versions, required permissions, expected safeguards, actual behavior, mitigation and the corrective test. Distinguish “requested auto-merge” from “merged”. Do not fabricate customer stories, security certifications or operational savings.

## SMM — engineering audience distribution
Publish real demos showing a policy evaluation, a blocked merge, a queued request, a stale-branch recovery and the audit trail. Use sanitized test repositories where needed. Link each demonstration to the matching operator guide and release. Use UTM tags and relevant engineering/release communities; avoid spam and manufactured engagement.

## CRM and adoption lifecycle
Do not require registration just to read docs or inspect the public source. Capture contact details only for explicit pilot, support or release-update opt-ins. Use pseudonymous IDs in the Google Sheets workbook and keep contact data in an approved CRM with consent, purpose, access controls and retention schedule. Lifecycle: visitor → opted-in maintainer → qualified evaluator → pilot team → active repository fleet → contributor / customer.

## ROI and KPIs
Measure PR cycle time, queue throughput, manual interventions, policy-related blocks, merge rework, failed deployment rate and maintainer time saved. Compare before/after only with a consistent measurement window and relevant repository scope.
- CTR = clicks / impressions.
- Activation = first successful policy evaluation / eligible onboarding sessions.
- CAC = attributable sales and marketing cost / new customers.
- ROAS = attributed revenue / ad spend.
- ROI = (attributed gross profit − attributable campaign cost) / attributable campaign cost.
Do not claim cost savings from raw queue count alone; include manual effort, CI cost and regressions. Use attributed gross profit where monetary ROI is reported.

## Google Sheets workbook
Copy `growth/google_sheets_dashboard.gs` into **Extensions → Apps Script** in a new Google Sheet and run `setupGrowthWorkbook()`. It creates Campaigns, CRM, Reputation, Content and Dashboard tabs with CTR, lead-rate, CAC, ROAS and gross-profit ROI formulas. It uses the active spreadsheet only and does not transmit data externally. Standardize UTM parameters; do not place OAuth tokens, webhook secrets, repository-private information or personal data in the workbook.

## Audit and rollout
Run `python growth/search_visibility_audit.py` from the repository root; use `--strict` in release validation.

1. Verify product claims and operator steps against current policy behavior.
2. Publish one end-to-end policy evaluation demo with sanitized repository data.
3. Confirm domain, canonical policy, sitemap and Search Console.
4. Share a verified release note with tagged links.
5. Review activation, PR cycle time, human intervention and support volume monthly.

**Primary conversion:** A maintainer evaluates a PR with an explicit policy and can trace why it was eligible, blocked or queued.


## 2027 market positioning, enterprise offer and competitive plan

### Market position
Position SAM as a **policy-first GitHub merge-control plane with auditable eligibility decisions and remote-state reconciliation**. The product value is not merely clicking auto-merge; it is explaining why a change is or is not eligible, recording the decision, preserving idempotency and verifying what GitHub actually did.

**Primary buyers:** platform engineering leaders, engineering productivity teams, DevOps leads and maintainers of organizations with many active repositories. **Daily users:** repository administrators and developers operating review/CI workflows.

### Competitive frame
The comparison set includes GitHub's built-in merge queue, Mergify, Graphite and Aviator. These products emphasize different combinations of queueing, stack awareness, batching, parallel CI and automation. SAM should not claim to beat them on throughput or feature breadth without benchmark evidence. Its wedge is readable Reaper-owned policy, fail-closed eligibility, a single guarded GitHub actuator and a durable decision/reconciliation trail. References: [GitHub merge queue](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/configuring-pull-request-merges/managing-a-merge-queue), [Mergify](https://mergify.com/product/merge-queue), [Graphite](https://graphite.com/guides/merge-queue-tools-options), [Aviator](https://www.aviator.co/).

### Enterprise packaging
- **Open Source:** local Control Center, CLI, policy checks and transparent GitHub integration.
- **Team Governance (future):** organization-wide policy templates, repository onboarding, queue visibility, audit export and managed support.
- **Enterprise (gated):** self-hosted deployment, SSO, RBAC, policy approvals, retention controls, SIEM/export adapters, incident support, audit evidence and explicit data-processing terms.

Keep GitHub branch protection authoritative. Do not claim that SAM bypasses required reviews or that a request-accepted API response is a completed merge. Cross-forge support is not a promise until an actuator and reconciliation adapter for that forge are implemented and tested.

### SaaS fit and revenue model
SAM has a credible future SaaS path as a **merge-policy observability and governance service**, but the GitHub actuator must remain least-privilege and auditable. Validate demand with a small design-partner group. Offer a self-hosted option for sensitive repositories. Commercial metrics can be per active repository, organization tier or managed support; choose only after usage and willingness-to-pay interviews. Multi-tenancy, SSO, secrets handling, isolation, audit retention and incident response are prerequisites—not marketing checkboxes.

### SEO and conversion architecture
Build a pillar page for GitHub merge queue automation and supporting guides for PR auto-merge policy, required review/status gates, stale CI evidence, queue failure recovery, GitHub branch protection and multi-repository governance. Target phrases: GitHub merge queue automation, safe pull request auto merge, GitHub PR policy engine, merge decision audit log, repository merge governance. Add comparison pages only when each feature is tested and dated. Conversion action: run policy verification on one repository → inspect a decision receipt → connect a least-privilege GitHub integration → evaluate team rollout.

### Market activity: first 90 days
1. **Days 1–30:** publish a safe auto-merge guide, an architecture diagram and a short demo showing blocked, eligible, requested and reconciled states.
2. **Days 31–60:** publish migration guides from native GitHub queue and common merge bots; invite maintainers to test policy receipts and report false-positive/false-negative cases.
3. **Days 61–90:** host a platform-engineering discussion, release a sanitized repository-fleet report template and recruit a small enterprise design-partner cohort.

### Growth scorecard
Track repositories successfully onboarded, policy evaluation volume, blocked decisions with missing evidence, eligible PRs successfully reconciled, duplicate side-effect prevention, queue wait time, main-branch incident rate, time-to-diagnose and qualified enterprise evaluations. Do not claim that SAM reduces incidents until measured against a defined baseline.

### Proof gates
Every merge outcome must be tied to the PR, tested head SHA, required check/review evidence, decision receipt, API response and later remote-state reconciliation. Keep security, branch-rule enforcement and actuator permissions independently reviewable.