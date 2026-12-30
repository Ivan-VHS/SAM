# Security Policy

## Scope

This policy covers the current `main` branch and published release tags of SAM, including policy evaluation, merge queue coordination, GitHub adapters, credentials handling, audit receipts and CI workflows. Experimental language adapters are not presumed production-authorized.

## Reporting a vulnerability

Do not publish access tokens, private repository data, exploitable workflow details, personal data, or weaponizable proof-of-concept material in a public issue or pull request.

Use GitHub private vulnerability reporting for this repository when it is enabled. If unavailable, contact the repository maintainer through a private GitHub channel and include the affected commit, component, permission scope, concise reproduction steps, impact and sanitized logs. Revoke exposed credentials immediately; never paste token values into reports.

## Security invariants

- Default-deny on missing, stale or ambiguous policy evidence.
- Require least-privilege credentials and never log secrets.
- Keep auto-merge operations bounded, auditable and fail-closed.
- Tests must use mocks or isolated repositories; do not run destructive merge or force-push tests against live repositories.
- An adapter or language implementation is not authorized for production side effects merely because it passes syntax tests.

## Response and disclosure

Reports are triaged for reproducibility, affected versions and privilege impact. No response-time SLA or long-term-support commitment is implied. Coordinate public disclosure after a fix or mitigation is available.
