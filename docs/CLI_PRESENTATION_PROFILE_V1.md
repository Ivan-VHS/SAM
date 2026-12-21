# SAM CLI presentation profile v1

Date: 2026-12-11

SAM is a command-line policy and merge-queue control plane. It does not currently ship a graphical desktop application, so the “Тон” desktop mockup does not justify adding a fictitious GUI, dashboard shell, or simulated process controls.

Adopt only the transferable terminal interaction principles:

- Use clear command grouping, stable headings, compact tables and predictable status placement.
- Keep stdout suitable for scripts when machine-readable output is requested; send human diagnostics to stderr without corrupting structured output.
- Report state using explicit words and exit codes. Color is optional enhancement, never the only status signal; honor non-TTY output and terminal color preferences.
- Show the next actionable item and the exact blocking reason before low-value decoration.
- Preserve policy evidence, branch/commit identifiers, and merge safety gates. A visual status must never imply that a merge was approved or completed when the underlying control plane has not reported that result.

Do not add a desktop framework or a browser shell merely for visual parity with GUI repositories.
