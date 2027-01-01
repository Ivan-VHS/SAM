# SAM — Market Operations Runbook (2027)

This document turns the product's market strategy into repeatable sales, demo, evaluation and CRM operations. The public product facts remain in the [landing page](../product-site/index.html) and [growth/SEO playbook](../docs/GROWTH_VISIBILITY_PLAYBOOK_2026.md).

## Ideal customer and buying group
**Primary evaluator:** Platform engineering lead / repository governance owner

Start with the person who owns the workflow. Identify the technical user, budget owner, security/procurement reviewer and final decision-maker before promising a team rollout.

## Demonstration run-of-show
**Opening:** state the exact customer problem, product maturity and intended outcome. Show the actual current build, version/commit and operating environment.

**Core walkthrough:** Show missing-evidence block → evaluate eligible PR → plan queue → request guarded GitHub auto-merge → reconcile remote state

**Close:** show the evidence artifact, list any unsupported step, and ask whether the demonstrated workflow matches the customer's acceptance criteria. Never simulate a hosted feature or imply a mocked screen is operational.

## Enterprise evaluation brief
**Objective:** determine whether SAM can solve one named workflow in the customer's environment.

**Discovery questions**
1. Which user/job is blocked today, and how is it currently completed?
2. Which platform, toolchain, source data and deployment boundary are involved?
3. What measurable output proves success?
4. Who approves the pilot and who owns security, support and procurement?

**Evaluation scope:** one named workflow, one supported environment, a customer-owned test dataset, an agreed acceptance checklist, an evaluation owner and a documented data boundary.

**Deliverables:** setup notes, demo recording from the real build, reproducible output/evidence, limitations register, open risks and a go/no-go recommendation.

**Acceptance:** the agreed workflow completes under documented conditions; evidence is reviewable; known gaps are visible; no unapproved data movement occurs.

**Security and support:** agree access, data retention, credential handling, vulnerability reporting, update ownership and support expectations before any production deployment.

**Commercial terms:** provide a quote only after scope, deployment, licensed components, support level, rights and jurisdiction are approved. No default price, SLA or certification is implied by this template.

**Product-specific boundary:** GitHub branch protection remains authoritative. Do not promise merge throughput gains, bypasses or unimplemented cross-forge support.

## Sales pipeline
1. **Opt-in lead:** the person explicitly requests contact or evaluation.
2. **Qualified evaluator:** use case, supported environment, decision owner and success evidence are known.
3. **Evaluation / pilot:** scope, owner, data boundary and acceptance criteria are agreed.
4. **Decision:** proceed to a scoped commercial proposal, revise scope or close as not a fit.
5. **Adoption:** onboarding and support are documented; success is measured from real workflow use.

## CRM usage
Use the shared `growth/google_sheets_dashboard.gs` workbook and `crm/lead-import-template.csv`. The repository template stores pseudonymous IDs only. Keep emails, phone numbers, credentials, customer media, device identifiers and sensitive notes in an approved CRM with appropriate access, consent/lawful basis, retention and deletion controls. Do not put personal information into Git commits or public issue trackers.

## Content publishing handoff
Use the 90-day calendar, keywords, competitor framing and KPIs in the linked growth playbook. Every content item must point to one real workflow, tested guide or release artifact. The demo, quick-start and enterprise evaluation page must agree on current capabilities and maturity.

## Post-demo follow-up
Send a factual recap: the workflow shown, environment, evidence produced, limitations, customer questions, owner and next action. Do not attach private logs or customer files to public repositories. Mark a lead as qualified only when the buyer, use case, environment and acceptance evidence are known.
