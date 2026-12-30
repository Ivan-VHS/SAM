# Repository Structure Profile — SAM

**Normative reference:** [Ivan-VHS Repository Structure Standard](https://github.com/Ivan-VHS/DAK/blob/main/docs/REPOSITORY_STRUCTURE_STANDARD.md).

This profile documents the current SAM layout from tracked paths. It does not assume that a top-level test directory or any planned module exists unless it is present and wired into CI.

## Canonical layout

| Concern | Existing canonical location | Responsibility |
|---|---|---|
| Project entry | README*.md, LICENSE and existing root guides | Scope, setup and product-facing explanation |
| Architecture and policy | docs/, policy/ | Technical documentation, policy rules and governance contracts |
| Command entrypoints | cmd/ | User/developer command surfaces; preserve existing invocations |
| Neural domain | neuro/ | Neural subsystem sources, models or domain-specific assets as actually implemented |
| Shared implementation | src/ | Shared product/library implementation |
| Machine contracts | contracts/ | Versioned interfaces and producer/consumer agreements |
| Data definitions | sql/ | SQL schema and query/migration assets |
| Engineering automation | scripts/, tools/ | Reproducible validation and maintenance helpers |
| Verification | Existing CI checks and test locations discovered by the workflow inventory | Do not invent an empty tests/ directory; first map actual test commands and fixtures |
| GitHub automation | .github/workflows/ | Build, validation, policy and release gates |
| Root build entry | Makefile and existing manifests | Canonical developer commands and build integration |

## Change rules

- Preserve cmd/ command names and expected relative paths until consumers are mapped.
- Keep neuro/, src/, contracts/ and policy/ distinct unless an interface/dependency analysis proves consolidation safe.
- Treat sql/ as a data contract; schema changes require migration and compatibility review.
- Do not treat a documentation statement or policy registry as evidence that a runtime capability is implemented.
- Add tests only alongside a real test framework/command; avoid placeholder directories.
