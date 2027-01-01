# DAK appearance adapter — Ivan-VHS/SAM

Scope: policy review, merge queue, evidence and governance dashboards.

This optional presentation adapter supplies Signal Gold, Ivory and Blackline tokens to the named governance surfaces. It is inert until the dashboard imports `theme.css` and sets `data-dak-theme` on its root. No policy, authorization or merge behavior is modified.

Surfaces: review.dashboard, policy.report, queue.surface, evidence.panel.

Guard: Does not grant repository permissions, execute merge actions or alter governance policy.

Test from the repository root: `node --test integrations/dak-appearance/adapter.test.mjs`. Canonical DAK contract: https://github.com/Ivan-VHS/DAK/blob/main/distribution/dak-appearance-theme-contract.v1.json
