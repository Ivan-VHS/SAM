# IVHS Foundry 133 — SAM typography profile

SAM does not currently expose the same shared `design-system/` CSS/QSS contract as the desktop-oriented repositories. This profile reserves a consistent typographic mapping for any SAM dashboard, web console or native GUI without changing CLI output formatting.

| Role | Family | Use |
|---|---|---|
| UI | Velin UI | Navigation, controls and assistant shell |
| Body | Mora Text | Explanations, conversations and documentation |
| Display | Noven Display | Short headings and dashboard summaries |
| Mono | Rune Mono | Tool traces, code, logs and structured output |
| Compact | Aven Compact | Dense activity lists and status chips |

Fallback chain: Ubuntu → Noto Sans → script-specific Noto fonts → host sans-serif. Keep code/log output on a monospaced fallback if IVHS fonts are not installed.

The Foundry v1 binaries are modified Noto Sans derivatives under OFL-1.1; they must be installed from the DAK type package before the named families are expected to resolve. The profile itself does not bundle font binaries.
