# SAM — SAFE AUTO-MERGE

<p align="center"><strong>POLICY-FIRST GITHUB DELIVERY / GUARDED ACTUATION</strong></p>
<p align="center">[English (US)](README.md) · [Українська](README.uk.md) · [Русский](README.ru.md) · [简体中文](README.zh-CN.md)</p>
<p align="center"><sub>SOVEREIGN EDITION 2027 · POLICY-FIRST DELIVERY CONTROL</sub></p>

## 1. 🜏 ONTOLOGICAL CONTRACT

SAM is a guarded GitHub delivery control plane: it evaluates pull-request eligibility, plans merge queues, records decisions, and reconciles remote merge state without taking authority away from GitHub branch protection.

## 2. ⚔️ SOVEREIGNTY DECLARATION

The policy engine and queue logic are locally inspectable, but real pull-request actuation depends on GitHub API access and repository permissions. The project does not provide an offline merge service or bypass GitHub review, checks, branch protection, or account authorization.

## 3. 🩸 BLOOD PACT SPEC

- Fail closed when required review/check evidence is missing or stale.
- Never treat a request-accepted response as a completed merge.
- Keep an idempotency boundary around side-effecting GitHub operations.
- Preserve decision receipts and reconciliation evidence.
- GitHub branch protection remains authoritative.

## 4. 🔮 STAGE Ω ROADMAP

Current: policy gate, merge queue planning, one guarded GitHub actuator, and remote-state reconciliation. Next: stronger decision receipts, cross-repository policy visibility, and queue observability. Ω: a verifiable delivery ledger from policy evaluation to confirmed host state; no bypass lane and no silent merge.

## 5. ⚙️ BOOTSTRAP CHAIN

SAM is launched as one application: `python -m sam` opens the local Control Center, while the same entry point routes read-only policy, diagnostics and fleet-inspection commands to the canonical `samctl` implementation. The GitHub auto-merge request path remains guarded and is not exposed as an implicit UI action.

~~~sh
python -m sam                       # one local Control Center
python -m sam verify                # workflow-contract verification
python -m sam audit                 # alias for workflow-contract verification
python -m sam doctor                # local tooling diagnostics
python -m sam fleet-list            # configured repository list
python -m sam fleet-audit           # local fleet hygiene audit
python -m sam fleet-dry-run         # safe auto-merge eligibility preview
make test-ecosystem-audit
~~~

## 6. 🛡️ THREAT MODEL MATRIX

| Threat surface | Control / response | Limit |
|---|---|---|
Missing/stale review or CI evidence,Fail closed; record the exact blocker.,Never infer approval from missing data.,Duplicate delivery / retry,Use idempotency keys and action receipts.,Exactly-once remote semantics cannot be assumed without host confirmation.,Merge request accepted but pending,Reconcile pull-request state from GitHub.,Accepted API request is not a completed merge.,Privilege or branch-rule bypass,Use least privilege; GitHub protections remain enabled.,SAM does not bypass required approvals or checks.

## 7. 📐 CONFORMANCE VECTORS

Run the documented fleet audit and ecosystem tests, then verify the matching CI run. Test allow/deny conditions and reconciliation with fixtures before authorizing writes.

~~~sh
make fleet-audit
make test-ecosystem-audit
~~~

The commands define a verification route, not a universal pass-rate promise. Check CI for the exact commit.

## 8. 🗣️ ERROR DIALECT

Preserve policy decision, PR number/revision, base/head, check and review evidence, GitHub API response, and reconciliation result. Use stable codes only where implementation defines them; no synthetic global error dialect is imposed.

Preserve policy result, pull-request revision, check/review evidence, GitHub response, and reconciliation state. Distinguish blocked, pending, rejected, and merged outcomes.

## 9. 🧬 ABI / TYPE ALGEBRA

`contracts/merge_gate.v1.json` defines the merge-gate contract. Reaper owns the human-readable policy and change-impact layer; SAM owns guarded actuation and queue/reconciliation. GitHub remains the authority for branch rules and final merge state.

## 10. ⏳ TEMPORAL ANCHOR

- Anchor date: **2026-12-28**
- Baseline commit: `292b83dc0822d9a6777327855a698127624fe8cb6303e8b40b0a4eb1e4cb3fff`
- Git tree object: `6cc48bb08b37a43d0c6adcbf677a809ad1e4f79ffe9ae06c68827036ead186cc`

Commit and Git tree IDs identify the exact baseline snapshot; they are native Git object IDs, not a fabricated SHA-3 digest or signed-release claim.

## 11. 🎭 AESTHETIC ARCHETYPE

Dark Architect / Command Rail: black-on-graphite control surface, severe status typography, narrow signal colours, evidence-first tables, and clear separation between planned, requested, pending, blocked, and merged states.

## 12. 🔄 ECOSYSTEM SYMBIOSIS

Reaper supplies policy and impact intelligence. SAM turns authorized decisions into GitHub requests. The ecosystem contract does not transfer repository ownership or override GitHub protection rules.

## 13. 🪦 ANTI-PATTERNS GRAVEYARD

No direct merge bypass. No fabricated approvals. No treating HTTP success as merge completion. No hidden credentials in source. No retry without idempotency. No claiming every catalogued action is enabled for every repository.

## 14. 📜 LICENSE AS COVENANT

Apache License 2.0. Preserve LICENSE, NOTICE, and third-party notices. The README does not add restrictions beyond the actual license.

## 15. ✍️ AUTHORIAL SIGNATURE

Repository owner / maintainer handle: `Ivan-VHS`. No personal GPG fingerprint is asserted; verify signed commits through GitHub metadata.

**Maintainer seal:** Ivan-VHS · SAM · Sovereign Edition 2027

---

<p align="center"><sub>Fail closed. Act once. Reconcile before claiming success.</sub></p>


## 6. 🧩 LANGUAGE AND INTEGRATION TOOLCHAIN

SAM uses **Reaper** as its canonical readable policy language through a pinned upstream reference runtime, and ships **SAM Integration Language (SIL) v1** for deterministic, declarative integration manifests. SIL compiles to a normalized JSON registry; it cannot execute shell commands or hold credentials.

```sh
python tools/samctl.py language info
python tools/samctl.py language install
python tools/samctl.py language verify
python tools/samctl.py integration validate
python tools/samctl.py integration compile
```

The local administration CLI validates managed operations, previews retirement of SAM-owned check/CLI registry entries, and cleans only allow-listed generated directories. Retirement is metadata-only; GitHub workflows, branch protection and live required checks are not removed.

```sh
python tools/samctl.py admin validate
python tools/samctl.py admin checks list
python tools/samctl.py admin cli list
python tools/samctl.py admin cleanup
```

See [SAM language and administration contract](docs/SAM_LANGUAGES_AND_ADMIN_V1.md), [SIL v1](docs/SIL_V1.md), and [administration v1](docs/SAM_ADMINISTRATION_V1.md).
