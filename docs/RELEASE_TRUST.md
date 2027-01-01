# Windows release trust

SAM's tagged Go release includes a Windows x64 orchestrator executable. The release workflow builds that executable on a Windows runner, optionally signs it with Authenticode, writes its SHA-256 sidecar, and includes it in the existing signed GitHub provenance attestation.

## Configure publisher signing

Create repository Actions secrets:

- `WINDOWS_SIGNING_CERT_BASE64`: Base64-encoded PFX containing a trusted code-signing certificate and private key.
- `WINDOWS_SIGNING_CERT_PASSWORD`: password for the PFX.

Optional Actions variable: `WINDOWS_SIGNING_TIMESTAMP_URL` (default `http://timestamp.digicert.com`).

Generate Base64 locally:

```powershell
[Convert]::ToBase64String([IO.File]::ReadAllBytes(".\publisher.pfx"))
```

Add these in **Settings → Secrets and variables → Actions**. Never commit the PFX, password, or private key. Only tag releases receive the signing secrets. If they are absent, the binary remains unsigned but still has a checksum and GitHub provenance.

## Verify

```powershell
Get-AuthenticodeSignature .\sam-mq-orchestrator-windows-x64.exe | Format-List Status, StatusMessage, SignerCertificate
Get-FileHash .\sam-mq-orchestrator-windows-x64.exe -Algorithm SHA256
gh attestation verify .\sam-mq-orchestrator-windows-x64.exe -R Ivan-VHS/SAM
```

A signature identifies the publisher, a checksum verifies the downloaded bytes, and an attestation links the file to its source workflow. None is a malware verdict or an antivirus bypass. SmartScreen and antivirus vendors still make their own decisions.
