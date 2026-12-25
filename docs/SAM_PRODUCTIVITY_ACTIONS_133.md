# SAM Productivity Actions v1 — 133 Reaper Actions

**Scope:** `Ivan-VHS/SAM`  
**Canonical source:** `dashboard/sam_productivity_133.rpr`  
**Integration bridge:** `dashboard/github_studio_pro.rpr`  
**Contract test:** `tests/sam_productivity_133.rpr`

SAM receives a fixed catalogue of 133 named operational actions across nine work areas. Every action has a stable ID, purpose, capability identifier, execution mode and distinct Reaper handler. The Reaper module is deterministic: it does not perform ambient network, GitHub, filesystem or credential operations.

## Execution model

| Mode | Meaning | Host mutation |
|---|---|---|
| `read` | Request verified repository, PR, check, review or audit evidence from a read adapter. | None in Reaper |
| `analyze` | Evaluate supplied evidence and return a typed analysis intent. | None |
| `plan` | Prepare an actionable plan or report manifest. | None |
| `request` | Produce the single permitted native GitHub auto-merge request intent after all gates pass. | Request-only host adapter |

The 133 handlers are individual exported `craft` functions. They share one dispatcher so catalogue identity, authorization scope and output contracts stay consistent rather than drifting across 133 copied implementations.

### Request context

`queue.request_github_automerge` accepts exactly 20 fields:

| Index | Field | Requirement |
|---:|---|---|
| 0 | scope | `sam_queue_dashboard` |
| 1 | repository | Non-empty `owner/name` text |
| 2 | PR number | Positive integer |
| 3–4 | base SHA, head SHA | Non-empty immutable commit identifiers |
| 5 | snapshot fresh | Must be true |
| 6 | evidence complete | Must be true |
| 7 | required checks present | Must be true |
| 8 | CI green | Must be true |
| 9–10 | approvals, required approvals | Integer counts; minimum policy is 1–10 |
| 11 | review threads resolved | Must be true |
| 12 | explicit PR auto-merge intent | Must be true |
| 13 | no blocking labels | Must be true |
| 14–15 | PR open, draft | Must be true / false |
| 16 | branch rules satisfied | Must be true |
| 17 | explicit human confirmation | Must be true |
| 18 | idempotency key | 16–128 characters, trimmed |
| 19 | audit receipt required | Must be true |

The function delegates final eligibility to `policy/reaper_merge_application.rpr`. It returns `GITHUB_AUTOMERGE_REQUEST_INTENT`, not a merge result. The host adapter must independently authorize the operation, apply rate limits, persist an idempotent receipt and reconcile the outcome from GitHub. An accepted request, queued PR and completed merge are different states. Unknown host outcomes remain unknown.

Missing, stale or ambiguous evidence fails closed. The module never issues immediate merges, force-pushes, bypasses CI/reviews/rulesets, changes repository settings or handles secret values.

## Reaper API

- `sam_action_catalog()` — all 133 action records.
- `sam_action_categories()` — nine action groups and their expected counts.
- `sam_action_lookup(action_id)` — exact action record or an empty list.
- `sam_action_catalog_valid()` — count, schema, uniqueness and single-request invariant.
- `sam_action_dispatch(action_id, context)` — typed read, analysis, plan or gated request intent.
- `sam_action_batch_plan(action_ids)` — safe multi-action plan; request actions are excluded.
- `sam_action_automerge_gate(context)` — validates the 20-field request context and invokes the canonical merge policy.
- `sam_action_manifest()` — machine-readable manifest for the integration surface.

## 133-action catalogue

### Fleet & repository operations (14)

| Action ID | Action | Mode | Purpose |
|---|---|---|---|
| `fleet.repository_inventory` | Repository inventory | read | Enumerate the repositories in the authorized SAM portfolio and normalize their identity and visibility. |
| `fleet.repository_health_score` | Repository health score | analyze | Score repository health from explicit maintenance, protection, workflow and ownership evidence. |
| `fleet.default_branch_audit` | Default branch audit | analyze | Compare default branches with the approved trunk policy and report mismatches. |
| `fleet.branch_protection_snapshot` | Branch protection snapshot | read | Capture a read-only snapshot of protection requirements without changing repository settings. |
| `fleet.ruleset_coverage` | Ruleset coverage | analyze | Measure which repositories have the expected branch rulesets and which evidence is missing. |
| `fleet.auto_merge_capability_matrix` | Auto-merge capability matrix | analyze | Map native auto-merge availability and allowed merge methods across repositories. |
| `fleet.permissions_least_privilege_audit` | Least-privilege permission audit | analyze | Identify excessive repository and workflow permissions from observable settings. |
| `fleet.archived_repository_scan` | Archived repository scan | analyze | Find archived repositories still referenced by active projects or automation. |
| `fleet.stale_repository_scan` | Stale repository scan | analyze | Detect repositories with outdated activity, workflows or maintenance evidence. |
| `fleet.repository_owner_map` | Repository owner map | read | Build an ownership view for repositories and their operational contacts. |
| `fleet.repository_language_inventory` | Language inventory | read | Summarize implementation languages and declared toolchains across the portfolio. |
| `fleet.workflow_inventory` | Workflow inventory | read | List repository workflows and their triggers, permissions and responsibility boundaries. |
| `fleet.required_status_context_audit` | Required status-context audit | analyze | Compare required status contexts with current workflow check names and report drift. |
| `fleet.cross_repo_readiness_report` | Cross-repository readiness report | analyze | Aggregate repository health, protection, CI and ownership evidence into one report. |

### Pull-request intake & lifecycle (16)

| Action ID | Action | Mode | Purpose |
|---|---|---|---|
| `pr.inbox_triage` | Pull-request inbox triage | analyze | Group open pull requests by urgency, missing evidence, risk and next required action. |
| `pr.metadata_snapshot` | Pull-request metadata snapshot | read | Capture normalized PR identity, author, target branch, head SHA and lifecycle state. |
| `pr.changed_file_inventory` | Changed-file inventory | read | Collect changed paths and file-level change counts for impact review. |
| `pr.diff_summary` | Diff summary | analyze | Produce a concise change summary from the observed PR diff without modifying it. |
| `pr.title_conventional_check` | Conventional title check | analyze | Validate the PR title against the repository's accepted Conventional Commits grammar. |
| `pr.description_completeness` | Description completeness check | analyze | Check whether the description explains intent, implementation, risks and verification. |
| `pr.template_compliance` | Pull-request template compliance | analyze | Verify that required template sections are present and adequately populated. |
| `pr.draft_readiness_check` | Draft readiness check | analyze | Assess whether the submitted evidence supports marking a draft ready for review. |
| `pr.base_branch_alignment` | Base-branch alignment | analyze | Detect PRs targeting an unexpected or obsolete base branch. |
| `pr.head_commit_fingerprint` | Head-commit fingerprint | read | Record the head SHA and evidence timestamp used by downstream decisions. |
| `pr.stale_pr_detection` | Stale pull-request detection | analyze | Identify inactive PRs and calculate age from verified activity timestamps. |
| `pr.duplicate_pr_detection` | Duplicate pull-request detection | analyze | Find likely duplicate PRs using titles, changed paths and target branches. |
| `pr.superseded_pr_detection` | Superseded pull-request detection | analyze | Identify PRs likely replaced by a newer branch or follow-up PR. |
| `pr.author_activity_summary` | Author activity summary | analyze | Summarize observable PR activity and response latency without inferring personal traits. |
| `pr.label_policy_review` | Label policy review | analyze | Check labels against SAM's blocking-label policy and flag ambiguous combinations. |
| `pr.lifecycle_timeline` | Pull-request lifecycle timeline | read | Reconstruct the PR's opened, reviewed, checked, queued and host-observed states. |

### Merge gate & policy intelligence (18)

| Action ID | Action | Mode | Purpose |
|---|---|---|---|
| `gate.evaluate_eligibility` | Evaluate merge eligibility | analyze | Evaluate a captured PR evidence snapshot through the canonical Reaper merge policy. |
| `gate.explain_blocking_reasons` | Explain blocking reasons | analyze | Return stable, human-readable explanations for every failed eligibility requirement. |
| `gate.evidence_completeness_check` | Evidence completeness check | analyze | Reject decisions when required check, review, SHA or repository-rule evidence is absent. |
| `gate.evidence_freshness_check` | Evidence freshness check | analyze | Reject stale snapshots and require re-evaluation when a decision-relevant SHA or state changes. |
| `gate.required_approval_calculation` | Required approval calculation | analyze | Calculate the minimum human approvals from the active policy and repository evidence. |
| `gate.review_dismissal_check` | Review dismissal check | analyze | Detect dismissed or superseded approvals that cannot satisfy the active gate. |
| `gate.code_owner_coverage` | Code-owner coverage | analyze | Verify that changed paths have the required code-owner review evidence. |
| `gate.required_checks_resolution` | Required-check resolution | analyze | Resolve required check names to observed status evidence and fail closed on ambiguity. |
| `gate.status_context_matching` | Status-context matching | analyze | Match required status contexts exactly and report missing, duplicate or conflicting contexts. |
| `gate.blocking_label_detection` | Blocking-label detection | analyze | Detect do-not-merge, WIP, hold and configured security-review blocking labels. |
| `gate.merge_method_compatibility` | Merge-method compatibility | analyze | Check whether the requested merge method is permitted by the repository policy. |
| `gate.conventional_title_validation` | Conventional-title validation | analyze | Validate the PR header and scope using the shared title policy. |
| `gate.protected_branch_policy_match` | Protected-branch policy match | analyze | Verify the PR target against the captured protected-branch policy snapshot. |
| `gate.ruleset_conflict_detection` | Ruleset conflict detection | analyze | Identify overlapping or contradictory repository rules that make eligibility unclear. |
| `gate.policy_version_compare` | Policy-version comparison | analyze | Compare decision results across two explicit, versioned policy snapshots. |
| `gate.policy_simulation` | Policy simulation | plan | Simulate a proposed policy against fixtures without changing live repository settings. |
| `gate.policy_regression_matrix` | Policy regression matrix | analyze | Run the policy decision matrix against positive, negative and boundary fixtures. |
| `gate.policy_drift_alert` | Policy drift alert | analyze | Report when deployed policy evidence differs from the approved version or contract. |

### CI, checks & test intelligence (16)

| Action ID | Action | Mode | Purpose |
|---|---|---|---|
| `ci.workflow_run_inventory` | Workflow-run inventory | read | Collect workflow-run status, conclusion, branch and commit linkage. |
| `ci.required_check_status` | Required-check status | read | Summarize required checks as successful, failed, pending, skipped or missing. |
| `ci.failed_job_diagnosis` | Failed-job diagnosis | analyze | Cluster failed job logs by likely failure class and point to the relevant run evidence. |
| `ci.flaky_check_detection` | Flaky-check detection | analyze | Detect checks with inconsistent outcomes across comparable commits and runs. |
| `ci.duration_regression_scan` | Duration-regression scan | analyze | Find check durations that regress against a verified baseline. |
| `ci.runner_capacity_report` | Runner-capacity report | analyze | Estimate queue pressure from observed runner wait and execution duration. |
| `ci.test_impact_selection` | Test-impact selection plan | plan | Recommend tests for changed components using repository-owned dependency evidence. |
| `ci.changed_component_test_map` | Changed-component test map | analyze | Map modified paths to declared components and their known test suites. |
| `ci.artifact_presence_check` | Artifact-presence check | read | Verify required workflow artifacts exist and are attached to the expected run. |
| `ci.artifact_provenance_verify` | Artifact-provenance verification | analyze | Check artifact identity, producing run, commit SHA and supplied attestations. |
| `ci.security_scan_presence` | Security-scan presence | read | Confirm that the required security scan evidence is present for the PR. |
| `ci.dependency_scan_presence` | Dependency-scan presence | read | Confirm that dependency review and vulnerability scan evidence is present. |
| `ci.coverage_delta_summary` | Coverage-delta summary | analyze | Compare coverage evidence with a pinned baseline and report material change. |
| `ci.build_matrix_consistency` | Build-matrix consistency | analyze | Detect missing or inconsistent OS, runtime and toolchain matrix jobs. |
| `ci.queue_check_wait_estimate` | Check-wait estimate | analyze | Estimate the remaining check wait from observed queue and duration data. |
| `ci.check_rerun_recommendation` | Check-rerun recommendation | plan | Prepare a reasoned rerun recommendation; never dispatch or rerun a job itself. |

### Review, security & ownership (14)

| Action ID | Action | Mode | Purpose |
|---|---|---|---|
| `trust.approval_ledger` | Approval ledger | read | List reviewer decisions with timestamps, commit association and current validity. |
| `trust.reviewer_assignment_gap` | Reviewer-assignment gap | analyze | Identify required review areas that have no eligible reviewer assigned. |
| `trust.stale_approval_detection` | Stale-approval detection | analyze | Detect approvals made before the current head commit or relevant policy change. |
| `trust.review_request_plan` | Review-request plan | plan | Prepare a reviewer request plan using ownership and workload evidence. |
| `trust.thread_resolution_audit` | Review-thread resolution audit | read | Check unresolved review conversations and their relation to the latest diff. |
| `trust.outdated_review_comment_scan` | Outdated-review-comment scan | analyze | Identify review comments whose diff positions or code context have changed. |
| `trust.change_request_summary` | Change-request summary | analyze | Summarize outstanding reviewer requests into a concise action list. |
| `trust.code_owner_decision_check` | Code-owner decision check | analyze | Verify required code-owner decisions are present for the changed file set. |
| `trust.secret_scan_evidence` | Secret-scan evidence | read | Inspect the status and provenance of secret-scanning evidence without exposing secret values. |
| `trust.vulnerability_severity_digest` | Vulnerability-severity digest | analyze | Aggregate vulnerability findings by severity and affected component. |
| `trust.dependency_risk_digest` | Dependency-risk digest | analyze | Summarize dependency age, advisories, reachability and update evidence. |
| `trust.license_policy_scan` | License-policy scan | analyze | Compare dependency license evidence with the repository's approved license policy. |
| `trust.sensitive_path_detection` | Sensitive-path detection | analyze | Flag changes to workflows, authentication, release and other sensitive paths. |
| `trust.security_review_gate` | Security-review gate | analyze | Verify that required security review evidence is complete before eligibility. |

### Queue, dependencies & scheduling (16)

| Action ID | Action | Mode | Purpose |
|---|---|---|---|
| `queue.waiting_room_inspection` | Waiting-room inspection | read | Inspect queued PR state, age, current gate result and observed host status. |
| `queue.position_estimate` | Queue-position estimate | analyze | Estimate a PR's queue position from the captured queue snapshot. |
| `queue.priority_score` | Queue-priority score | analyze | Calculate an explainable priority score from age, readiness, dependencies and risk. |
| `queue.dependency_graph_build` | Dependency-graph build | analyze | Build a graph of declared PR and repository dependencies. |
| `queue.topological_order_plan` | Topological-order plan | plan | Produce a dependency-safe queue order without changing live queue state. |
| `queue.merge_conflict_risk_estimate` | Merge-conflict risk estimate | analyze | Estimate conflict risk from changed-path overlap and base/head evidence. |
| `queue.batch_compatibility_check` | Batch-compatibility check | analyze | Check whether candidate PRs can share a bounded speculative test batch. |
| `queue.batch_candidate_plan` | Batch-candidate plan | plan | Prepare bounded candidate batches while respecting the configured queue capacity. |
| `queue.serial_merge_plan` | Serial merge plan | plan | Prepare a deterministic single-file queue sequence for host auto-merge requests. |
| `queue.capacity_forecast` | Queue-capacity forecast | analyze | Forecast queue throughput and waiting time from observed service rates. |
| `queue.lease_expiry_audit` | Lease-expiry audit | analyze | Detect expired or conflicting queue leases and recommend safe recovery. |
| `queue.idempotency_collision_scan` | Idempotency-collision scan | analyze | Detect reused idempotency keys across distinct PR snapshots or requests. |
| `queue.retry_backoff_plan` | Retry-backoff plan | plan | Calculate a bounded retry schedule for transient host failures. |
| `queue.stuck_entry_detection` | Stuck-entry detection | analyze | Find queue entries with no observable progress beyond the configured threshold. |
| `queue.starvation_detection` | Queue-starvation detection | analyze | Identify ready entries repeatedly bypassed by higher-priority work. |
| `queue.request_github_automerge` | Request GitHub native auto-merge | request | Prepare the sole authorized GitHub mutation intent after all canonical gates pass; GitHub performs the merge. |

### Audit, receipts & recovery (14)

| Action ID | Action | Mode | Purpose |
|---|---|---|---|
| `audit.receipt_lookup` | Decision-receipt lookup | read | Retrieve the decision receipt for a repository, PR, head SHA or idempotency key. |
| `audit.receipt_chain_verify` | Receipt-chain verification | analyze | Verify receipt linkage, sequence and integrity metadata. |
| `audit.decision_replay` | Decision replay | analyze | Recompute a previous decision from its captured evidence and policy version. |
| `audit.evidence_bundle_export` | Evidence-bundle export plan | plan | Prepare a portable evidence bundle manifest without exporting secrets. |
| `audit.policy_trace_export` | Policy-trace export | plan | Prepare the reason-code trace and policy version for audit review. |
| `audit.actor_authority_report` | Actor-authority report | analyze | Summarize the actor, capability and scope associated with each decision. |
| `audit.side_effect_ledger` | Side-effect ledger | read | Inspect the ledger of attempted host actions and their idempotency keys. |
| `audit.host_result_reconcile` | Host-result reconciliation | analyze | Compare requested auto-merge actions with the separately observed GitHub outcome. |
| `audit.unknown_outcome_triage` | Unknown-outcome triage | analyze | Keep timeouts and ambiguous host responses pending until authoritative state is observed. |
| `audit.timeout_classification` | Timeout classification | analyze | Classify transient, terminal and unknown host timeouts from response evidence. |
| `audit.retry_safety_check` | Retry-safety check | analyze | Verify that retrying a host request will preserve idempotency and receipt continuity. |
| `audit.reconciliation_gap_report` | Reconciliation-gap report | analyze | Find requests without a final accepted, queued, cancelled or completed host observation. |
| `audit.retention_policy_audit` | Retention-policy audit | analyze | Check receipt and evidence retention against the configured storage policy. |
| `audit.tamper_evidence_check` | Tamper-evidence check | analyze | Detect missing or inconsistent integrity evidence in stored decision records. |

### Release, delivery & notifications (13)

| Action ID | Action | Mode | Purpose |
|---|---|---|---|
| `delivery.release_readiness_review` | Release-readiness review | analyze | Aggregate approved PR, check, provenance and rollout evidence for a release. |
| `delivery.version_consistency_check` | Version-consistency check | analyze | Compare package, manifest, tag and changelog versions for consistency. |
| `delivery.changelog_coverage` | Changelog-coverage check | analyze | Check whether user-facing changes are represented in the release notes. |
| `delivery.artifact_manifest_verify` | Artifact-manifest verification | analyze | Validate release artifact names, hashes and expected platform coverage. |
| `delivery.provenance_attestation_check` | Provenance-attestation check | analyze | Verify that release artifacts have the required build provenance evidence. |
| `delivery.deployment_evidence_review` | Deployment-evidence review | read | Inspect deployment status and environment evidence associated with a release. |
| `delivery.rollback_readiness_review` | Rollback-readiness review | analyze | Check that a release has a documented, verifiable rollback path. |
| `delivery.environment_promotion_plan` | Environment-promotion plan | plan | Prepare an ordered promotion plan with explicit gates and human approvals. |
| `delivery.notification_digest` | Operational notification digest | plan | Prepare a concise digest of queue, gate and host-state changes. |
| `delivery.owner_escalation_plan` | Owner-escalation plan | plan | Prepare escalation targets and evidence for unresolved critical blockers. |
| `delivery.sla_breach_forecast` | SLA-breach forecast | analyze | Estimate risk of missing an operational target from observed age and throughput. |
| `delivery.release_blocker_summary` | Release-blocker summary | analyze | Summarize the remaining policy, CI, security and provenance blockers. |
| `delivery.post_merge_verification_plan` | Post-merge verification plan | plan | Prepare post-merge checks and evidence capture; do not claim completion until observed. |

### Productivity, reporting & continuous improvement (12)

| Action ID | Action | Mode | Purpose |
|---|---|---|---|
| `productivity.daily_queue_brief` | Daily queue brief | plan | Prepare a prioritized operational brief of ready, blocked and aging pull requests. |
| `productivity.weekly_repo_digest` | Weekly repository digest | plan | Summarize repository health, maintenance drift and notable delivery changes. |
| `productivity.workload_balance_report` | Workload-balance report | analyze | Compare review demand with available reviewer capacity using activity evidence. |
| `productivity.review_latency_report` | Review-latency report | analyze | Measure time to first review and subsequent review response from timestamps. |
| `productivity.cycle_time_dashboard` | Cycle-time dashboard | analyze | Calculate PR cycle time across intake, review, checks, queue and host reconciliation. |
| `productivity.merge_throughput_metrics` | Merge-throughput metrics | analyze | Measure observed completed merges separately from auto-merge requests. |
| `productivity.bottleneck_analysis` | Operational bottleneck analysis | analyze | Identify the slowest evidenced stage in the end-to-end merge flow. |
| `productivity.repetitive_failure_clustering` | Repeated-failure clustering | analyze | Group recurring CI and integration failures into actionable categories. |
| `productivity.actionable_backlog_generator` | Actionable-backlog generator | plan | Prepare a ranked maintenance backlog from verified recurring operational issues. |
| `productivity.maintenance_window_plan` | Maintenance-window plan | plan | Propose a low-risk maintenance window from queue and workflow activity. |
| `productivity.workflow_efficiency_report` | Workflow-efficiency report | analyze | Compare workflow wait, run time, failure and rerun evidence for optimization. |
| `productivity.operational_summary_export` | Operational-summary export | plan | Prepare a sanitized summary of queue, policy, audit and productivity metrics. |

## Verification

Run:

```sh
make test-productivity-133
```

The dedicated GitHub Actions workflow installs a pinned Reaper reference runtime, checks the module and test source, executes the contract test, and requires the exact marker `SAM_PRODUCTIVITY_133:PASS`. A Reaper source file or a green syntax check alone does not certify that all external host adapters are connected.
