# SAM: Local Ecosystem Control Center

> **Shared style canon:** [Ivan-VHS / Infernal Systems](IVAN_VHS_STYLE_MANIFESTO.md) · [AI context](SYSTEM_CONTEXT.prompt)


<p align="center"><strong>A policy-first control plane for safe GitHub pull-request auto-merge.</strong></p>
<p align="center">[English](README.md) · [简体中文](README.zh-CN.md) · [Русский](README.ru.md) · [Українська](README.uk.md)</p>

<p align="center"><img src="docs/uiux/hero.svg" alt="SAM visual identity and control-plane preview" width="100%"></p>
<p align="center"><sub>Visual concept preview, not a live operational dashboard.</sub></p>

SAM is one guarded GitHub delivery control application: the local Control Center and the CLI share the same policy, queue-planning, audit and reconciliation core. It evaluates pull-request eligibility, records decisions, and reconciles remote merge state without taking authority away from GitHub branch protection.

SAM evaluates pull-request eligibility, plans merge queues, records idempotent decisions, and reconciles host results. Reaper remains the canonical owner of readable merge policy.

## Highlights

- Fail-closed eligibility checks for reviews and required status checks.
- Queue planning and auditable decision receipts.
- Reconciliation of GitHub-side merge state.
- Reaper-native Capability Forge with 6,448 addressable actions across 64 operational domains, bounded pagination and one guarded auto-merge request path.
- One production GitHub actuator with least-privilege permissions.
- 133 Reaper productivity actions for repository, PR, policy, CI, review, queue, audit and delivery operations.
- Reaper Capability Forge with 6,448 addressable actions across 64 operational domains, bounded pagination and one guarded auto-merge request path.

- Fail closed when required review/check evidence is missing or stale.
- Never treat a request-accepted response as a completed merge.
- Keep an idempotency boundary around side-effecting GitHub operations.
- Preserve decision receipts and reconciliation evidence.
- GitHub branch protection remains authoritative.

## 4. 🔮 FINAL STAGE ROADMAP

Current: policy gate, merge queue planning, one guarded GitHub actuator, and remote-state reconciliation. Next: stronger decision receipts, cross-repository policy visibility, and queue observability. Final stage: a verifiable delivery ledger from policy evaluation to confirmed host state; no bypass lane and no silent merge.

## 5. ⚙️ BOOTSTRAP CHAIN

Run `python sam.py` to open the local Control Center. Use `python sam.py --help` for the control-plane CLI, or `python sam.py cli verify --repo .` to run a CLI command through the same application entry point. The legacy `sam_app.py` and `tools/samctl.py` modules remain implementation modules, not separate products.


SAM consumes Reaper policy/impact contracts and calls the configured GitHub integration. The documented audit route is Make-based; no self-hosting compiler or dependency-free binary is claimed.

~~~sh
make fleet-audit
make test-ecosystem-audit
~~~

## Safety boundary

SAM requests GitHub auto-merge; it does not immediately merge pull requests or bypass branch protection, approvals, or required checks. GitHub remains responsible for enforcing repository rules.

**Explore:** [133 Reaper productivity actions](docs/SAM_PRODUCTIVITY_ACTIONS_133.md) · [Capability Forge 6,448](docs/CAPABILITY_FORGE_6448.md) · [Architecture](ARCHITECTURE.md) · [Merge gate contract](contracts/merge_gate.v1.json) · [Documentation](docs/) · [Releases](https://github.com/Ivan-VHS/SAM/releases) · [License](LICENSE)


## Market, enterprise and growth strategy

See the [2027 market positioning, enterprise packaging, SaaS fit, SEO and 90-day growth plan](docs/GROWTH_VISIBILITY_PLAYBOOK_2026.md). It distinguishes current capabilities from commercial roadmap items and defines measurable adoption goals.


## Product site and market operations

- **Public product page source:** [product-site/index.html](product-site/index.html)
- **Quick start, team evaluation and alternatives:** [product-site/guides/](product-site/guides/)
- **Market, demo and enterprise runbook:** [marketing/GO_TO_MARKET_SYSTEM.md](marketing/GO_TO_MARKET_SYSTEM.md)
- **Privacy-safe CRM import template:** [marketing/crm/lead-import-template.csv](marketing/crm/lead-import-template.csv)
- **Search and growth strategy:** [docs/GROWTH_VISIBILITY_PLAYBOOK_2026.md](docs/GROWTH_VISIBILITY_PLAYBOOK_2026.md)

The product site is a static source in this repository. Its quality workflow checks titles, descriptions, headings, structured data, local links and accessibility basics. After this change is merged, enable **Settings → Pages → Build and deployment → Source: GitHub Actions** to publish it. Verify the generated Pages URL before adding canonical URLs, a sitemap or a custom domain. The CRM template contains pseudonymous IDs only; keep contact data in an approved CRM, not in Git.
