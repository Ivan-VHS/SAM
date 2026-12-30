# SAM local administration v1

The administrative registry controls SAM-owned metadata only. It is not a proxy for GitHub settings.

## Check and CLI retirement

A retirement is a state transition from `active` to `retired` in `contracts/managed_ops.v1.json`. It keeps the row and its source reference, records a reason and timestamp, and appends an audit event. It does not delete a workflow or remove a required status check at GitHub. Rows marked `external` cannot be retired.

Preview first. To apply, supply both `--apply` and `--confirm <exact-id>`, plus a reason of 8–240 characters. This exact-ID check protects against accidental target substitution.

## Generated-artifact cleanup

The only allowed roots are `.sam-cache`, `.sam-generated`, and `.sam-logs`. Cleanup is dry-run by default and requires `--apply --confirm CLEAN-SAM` to remove files. Symlinks, non-regular files, and paths resolving outside the repository are skipped.

The Reaper runtime under `.sam-runtime/reaper` is intentionally not part of this cleanup. Its separate removal operation requires `language uninstall --confirm REMOVE-REAPER`.

## Explicit exclusions

No operation in this module changes GitHub rulesets, branch protections, pull-request approvals, live status checks, GitHub Actions workflows, external CLI installations, source files, or system-wide package installations.
