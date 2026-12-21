# Repository Agent Rules

Read [README.md](README.md), [ARCHITECTURE.md](ARCHITECTURE.md), [PRODUCT_SYSTEM.md](PRODUCT_SYSTEM.md), [CONTROL_CENTER.md](CONTROL_CENTER.md) and the applicable policy documents before making changes.



## Continuity Doctrine — mandatory

Before changing code, data, documentation, automation, CI or release behavior, read [Continuity Doctrine v1](docs/CONTINUITY_DOCTRINE_V1.md).

- Treat its ten laws and all 100 controls (C001–C100) as normative repository rules.
- Each control must have a stack-native executable tool, validator, test, CI gate, runtime guard or equivalent verifiable mechanism, with owner and evidence. No empty controls, waivers or inapplicable status.
- Preserve existing repository-specific architecture, ownership, security, product and AutoForge rules. The doctrine supplements them; it does not authorize cross-repository ownership changes or generic rewrites.
- Do not use names, characters, factions, places, slogans, symbols, distinctive iconography or copied text from another fictional setting. Keep all terminology original and neutral.
- Do not claim implementation or production readiness from a policy, roadmap, mock, manifest, catalog or unrun check. Report exact evidence and remaining gaps.
- For every change, preserve contracts, use bounded resources, test failure paths, keep rollback possible and update the evidence ledger.


## SAM-specific safeguards

- Keep the canonical policy contract authoritative; adapters must demonstrate behavioral parity.
- Re-evaluate pull-request head SHA, required reviews, branch protection and required CI results immediately before eligibility decisions.
- Missing, stale, pending or unknown evidence means blocked, not eligible.
- Use GitHub auto-merge only after all required conditions are satisfied. Never substitute immediate merge, force-push or protection bypass.
- Keep decisions deterministic, idempotent, auditable and safe under retries or concurrent queue updates.
- Preserve the existing polyglot adapter boundaries and do not let secondary adapters redefine canonical policy semantics.
