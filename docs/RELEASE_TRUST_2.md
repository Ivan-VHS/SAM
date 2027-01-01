# IVHS Release Trust — SAM

This repository uses the shared release-trust workflow maintained in [Builder-UPT](https://github.com/Ivan-VHS/Builder-UPT).

## Automatic release handling

When a GitHub Release is published, `.github/workflows/release-trust.yml` calls the shared workflow. It downloads the release assets, signs directly attached Windows PE files when Azure Artifact Signing is configured, verifies Authenticode signatures, writes `RELEASE-TRUST.json` and `SHA256SUMS.txt`, creates a GitHub release-verification attestation, and updates the Release assets.

The workflow can also be started manually by selecting an existing release tag.

## Enable Authenticode signing

Create a GitHub Actions environment named `release-signing` in this repository.

Add the following **environment secrets**:

- `AZURE_CLIENT_ID`
- `AZURE_TENANT_ID`
- `AZURE_SUBSCRIPTION_ID`

Add these **environment variables**:

- `ARTIFACT_SIGNING_ENDPOINT` — regional Azure Artifact Signing endpoint.
- `ARTIFACT_SIGNING_ACCOUNT` — signing account name.
- `ARTIFACT_SIGNING_PROFILE` — certificate profile name.

Create an Entra ID federated credential for GitHub Actions:

- Issuer: `https://token.actions.githubusercontent.com`
- Subject: `repo:Ivan-VHS/SAM:environment:release-signing`
- Audience: `api://AzureADTokenExchange`

Grant the identity the **Artifact Signing Certificate Profile Signer** role for the selected certificate profile. Complete Microsoft's publisher identity validation and provision the Azure Artifact Signing account/profile first.

Keep private keys and credentials out of Git. Use the GitHub environment settings and OIDC.

## Scope and limitations

- With no signing configuration, the workflow does not sign files. It still creates release hashes and a GitHub attestation, and records that Authenticode signing was not configured.
- The shared workflow signs Windows binaries attached as separate release assets (`.exe`, `.dll`, `.msi`, `.msix`, `.sys`). An executable inside a ZIP or another archive must be signed in this repository's build job before that archive is assembled.
- GitHub attestations make the release verifiable; they are not Microsoft Defender allowlisting and do not declare a file harmless.
- Authenticode identifies the publisher and protects integrity. It does not disable antivirus scanning or guarantee that SmartScreen warnings disappear. SmartScreen reputation accumulates over time.
- Never use Defender exclusions, weaken SmartScreen, or ask users to disable protection to install a release.

## False positives

For a genuinely clean file that is incorrectly detected, preserve the exact file and SHA-256 hash, record the detection name and engine/signature version, then submit the binary through the [Microsoft Security Intelligence submission portal](https://www.microsoft.com/en-us/wdsi/filesubmission). Submit the exact affected file and its provenance; do not request blanket exclusions.

## Local verification

On Windows PowerShell:

```powershell
Get-AuthenticodeSignature .\YourApp.exe | Format-List Status, StatusMessage, SignerCertificate
Get-FileHash .\YourApp.exe -Algorithm SHA256
```

With GitHub CLI:

```powershell
gh attestation verify .\YourApp.exe -R Ivan-VHS/SAM
```

Replace `YourApp.exe` with the exact downloaded release asset.
