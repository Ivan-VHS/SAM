[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)]
    [string[]]$Paths
)

$ErrorActionPreference = "Stop"

$certificateBase64 = $env:WINDOWS_SIGNING_CERT_BASE64
$certificatePassword = $env:WINDOWS_SIGNING_CERT_PASSWORD
$timestampUrl = $env:WINDOWS_SIGNING_TIMESTAMP_URL
if ([string]::IsNullOrWhiteSpace($timestampUrl)) {
    $timestampUrl = "http://timestamp.digicert.com"
}

if ([string]::IsNullOrWhiteSpace($certificateBase64) -and
    [string]::IsNullOrWhiteSpace($certificatePassword)) {
    Write-Host "AUTHENTICODE_SIGNING=SKIPPED (publisher certificate secrets are not configured)."
    return
}

if ([string]::IsNullOrWhiteSpace($certificateBase64) -or
    [string]::IsNullOrWhiteSpace($certificatePassword)) {
    throw "Both WINDOWS_SIGNING_CERT_BASE64 and WINDOWS_SIGNING_CERT_PASSWORD must be configured."
}

if ($Paths.Count -eq 0) {
    throw "At least one executable path must be provided."
}

$resolvedFiles = foreach ($path in $Paths) {
    $resolved = Resolve-Path -LiteralPath $path -ErrorAction Stop
    if (-not (Test-Path -LiteralPath $resolved.Path -PathType Leaf)) {
        throw "Signing target is not a file: $path"
    }
    $resolved.Path
}

$resolvedFiles = @($resolvedFiles | Select-Object -Unique)
if ($resolvedFiles.Count -eq 0) {
    throw "No executable files were resolved for signing."
}

$certificatePath = Join-Path ([IO.Path]::GetTempPath()) ("ivhs-code-signing-" + [Guid]::NewGuid().ToString("N") + ".pfx")
$certificateBytes = $null

try {
    try {
        $certificateBytes = [Convert]::FromBase64String($certificateBase64)
    }
    catch {
        throw "WINDOWS_SIGNING_CERT_BASE64 is not valid Base64."
    }

    [IO.File]::WriteAllBytes($certificatePath, $certificateBytes)

    $flags = [System.Security.Cryptography.X509Certificates.X509KeyStorageFlags]::EphemeralKeySet
    $certificate = [System.Security.Cryptography.X509Certificates.X509Certificate2]::new(
        $certificatePath,
        $certificatePassword,
        $flags
    )

    if (-not $certificate.HasPrivateKey) {
        throw "The configured PFX does not contain a private key."
    }
    if ($certificate.NotBefore -gt (Get-Date) -or $certificate.NotAfter -le (Get-Date)) {
        throw "The code-signing certificate is not currently within its validity period."
    }

    $hasCodeSigningEku = $false
    foreach ($extension in $certificate.Extensions) {
        if ($extension -is [System.Security.Cryptography.X509Certificates.X509EnhancedKeyUsageExtension]) {
            foreach ($oid in $extension.EnhancedKeyUsages) {
                if ($oid.Value -eq "1.3.6.1.5.5.7.3.3") {
                    $hasCodeSigningEku = $true
                }
            }
        }
    }
    if (-not $hasCodeSigningEku) {
        throw "The certificate does not include the Code Signing EKU (1.3.6.1.5.5.7.3.3)."
    }

    $securePassword = ConvertTo-SecureString $certificatePassword -AsPlainText -Force
    $importedCertificates = @(Import-PfxCertificate -FilePath $certificatePath -CertStoreLocation Cert:\CurrentUser\My -Password $securePassword -ErrorAction Stop)
    $signingCertificate = $importedCertificates |
        Where-Object { $_.HasPrivateKey -and $_.Thumbprint -eq $certificate.Thumbprint } |
        Select-Object -First 1
    if (-not $signingCertificate) {
        throw "The publisher certificate could not be imported into the temporary current-user certificate store."
    }
    $signingThumbprint = $signingCertificate.Thumbprint

    $signTool = Get-Command signtool.exe -ErrorAction SilentlyContinue
    if ($signTool) {
        $signToolPath = $signTool.Source
    }
    else {
        $programFilesX86 = [Environment]::GetEnvironmentVariable("ProgramFiles(x86)")
        $kitsRoot = Join-Path $programFilesX86 "Windows Kits\10\bin"
        $candidate = Get-ChildItem -LiteralPath $kitsRoot -Filter signtool.exe -Recurse -ErrorAction SilentlyContinue |
            Where-Object { $_.Directory.Name -eq "x64" } |
            Sort-Object -Property FullName -Descending |
            Select-Object -First 1
        if (-not $candidate) {
            throw "signtool.exe was not found. Install the Windows SDK on the release runner."
        }
        $signToolPath = $candidate.FullName
    }

    foreach ($file in $resolvedFiles) {
        Write-Host ("AUTHENTICODE_SIGNING=STARTED file=" + [IO.Path]::GetFileName($file))
        & $signToolPath sign /fd SHA256 /tr $timestampUrl /td SHA256 /s My /sha1 $signingThumbprint $file
        if ($LASTEXITCODE -ne 0) {
            throw ("signtool sign failed for " + [IO.Path]::GetFileName($file) + " (exit " + $LASTEXITCODE + ").")
        }

        & $signToolPath verify /pa /all /v $file
        if ($LASTEXITCODE -ne 0) {
            throw ("Authenticode verification failed for " + [IO.Path]::GetFileName($file) + " (exit " + $LASTEXITCODE + ").")
        }

        $signature = Get-AuthenticodeSignature -LiteralPath $file
        if ($signature.Status -ne [System.Management.Automation.SignatureStatus]::Valid) {
            throw ("Windows reports an invalid Authenticode signature for " + [IO.Path]::GetFileName($file) + ": " + $signature.StatusMessage)
        }

        Write-Host ("AUTHENTICODE_SIGNING=VERIFIED file=" + [IO.Path]::GetFileName($file))
    }
}
finally {
    if ($signingThumbprint) {
        Remove-Item -LiteralPath ("Cert:\CurrentUser\My\" + $signingThumbprint) -Force -ErrorAction SilentlyContinue
    }
    if (Test-Path -LiteralPath $certificatePath) {
        Remove-Item -LiteralPath $certificatePath -Force -ErrorAction SilentlyContinue
    }
    if ($null -ne $certificateBytes) {
        [Array]::Clear($certificateBytes, 0, $certificateBytes.Length)
    }
}
