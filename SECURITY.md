# Security policy — SAM

## Scope

This policy covers merge eligibility, repository permissions, adapter behavior, contract parsing, CI and release automation.

## Reporting a vulnerability

Do not publish credentials, exploit details or unpatched vulnerability reports in a public issue or pull request. Use GitHub's **Report a vulnerability** / private vulnerability reporting facility when enabled. Otherwise contact the repository maintainer privately through GitHub with the affected revision/path, impact and a safe reproduction. Never include active credentials or private user data.

## Safe operation

- Never commit tokens, passwords, private keys or production environment files.
- Keep GitHub Actions permissions minimal and do not expose secrets to untrusted pull-request code.
- The remote GitHub adapter must request auto-merge only; repository rules remain the final merge gate.
- Treat API responses, PR metadata and imported policy inputs as untrusted data.
- Keep actions idempotent, permission-scoped and auditable.
- Revoke exposed credentials immediately; deleting a secret from the current branch does not remove historical copies.
