[CmdletBinding()]
param(
    [string]$WorkspaceRoot = (Split-Path -Parent (Split-Path -Parent $PSScriptRoot)),
    [string]$CodexConfigPath = (Join-Path $HOME '.codex\config.toml')
)
$ErrorActionPreference = 'Stop'
$SamRoot = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$WorkspaceRoot = (Resolve-Path $WorkspaceRoot).Path
foreach ($tool in @('python', 'git', 'gh', 'docker')) {
    if (-not (Get-Command $tool -ErrorAction SilentlyContinue)) { throw "Required command not found: $tool" }
}
$pythonVersionText = (& python -c "import sys; print('.'.join(map(str, sys.version_info[:3])))").Trim()
if ($LASTEXITCODE -ne 0 -or [version]$pythonVersionText -lt [version]'3.11') { throw 'Python 3.11 or newer is required.' }
& gh auth status --hostname github.com | Out-Null
if ($LASTEXITCODE -ne 0) { throw 'Authenticate GitHub CLI first: gh auth login --hostname github.com --git-protocol https --web' }
& docker info | Out-Null
if ($LASTEXITCODE -ne 0) { throw 'Docker Desktop is installed but its engine is not running.' }
$builderRoot = Get-ChildItem -LiteralPath $WorkspaceRoot -Directory -ErrorAction SilentlyContinue |
    Where-Object { Test-Path (Join-Path $_.FullName 'builder_upt\mcp_server.py') } |
    Select-Object -First 1
if (-not $builderRoot) { Write-Warning 'Builder-UPT checkout was not found directly under WorkspaceRoot. Install it there to enable builder_upt.' }
$githubRunner = Join-Path $SamRoot 'scripts\run-github-mcp.ps1'
$localServer = Join-Path $SamRoot 'sam\bridge\mcp_server.py'
$quote = { param([string]$Value) ConvertTo-Json -InputObject $Value -Compress }
$lines = [System.Collections.Generic.List[string]]::new()
$lines.Add('# BEGIN SAM GITHUB BRIDGE — managed by SAM installer')
$lines.Add('[mcp_servers.github]')
$lines.Add('command = "powershell.exe"')
$lines.Add('args = [' + (& $quote '-NoProfile') + ', ' + (& $quote '-ExecutionPolicy') + ', ' + (& $quote 'Bypass') + ', ' + (& $quote '-File') + ', ' + (& $quote $githubRunner) + ']')
$lines.Add('startup_timeout_sec = 60')
$lines.Add('tool_timeout_sec = 3600')
$lines.Add('')
$lines.Add('[mcp_servers.sam_local]')
$lines.Add('command = "python"')
$lines.Add('args = [' + (& $quote $localServer) + ']')
$lines.Add('startup_timeout_sec = 30')
$lines.Add('tool_timeout_sec = 3600')
$lines.Add('')
$lines.Add('[mcp_servers.sam_local.env]')
$lines.Add('SAM_WORKSPACE_ROOTS = ' + (& $quote $WorkspaceRoot))
if ($builderRoot) {
    $lines.Add('')
    $lines.Add('[mcp_servers.builder_upt]')
    $lines.Add('command = "python"')
    $lines.Add('args = ["-m", "builder_upt.mcp_server"]')
    $lines.Add('startup_timeout_sec = 30')
    $lines.Add('tool_timeout_sec = 3600')
    $lines.Add('')
    $lines.Add('[mcp_servers.builder_upt.env]')
    $lines.Add('BUILDER_UPT_ALLOWED_ROOTS = ' + (& $quote $WorkspaceRoot))
    $lines.Add('PYTHONPATH = ' + (& $quote $builderRoot.FullName))
}
$lines.Add('# END SAM GITHUB BRIDGE')
$block = $lines -join [Environment]::NewLine
$configDirectory = Split-Path -Parent $CodexConfigPath
New-Item -ItemType Directory -Force -Path $configDirectory | Out-Null
$existing = if (Test-Path $CodexConfigPath) { [System.IO.File]::ReadAllText($CodexConfigPath) } else { '' }
$begin = '# BEGIN SAM GITHUB BRIDGE — managed by SAM installer'
$end = '# END SAM GITHUB BRIDGE'
$pattern = '(?s)\r?\n?' + [regex]::Escape($begin) + '.*?' + [regex]::Escape($end) + '\r?\n?'
if ($existing -match [regex]::Escape($begin)) {
    if ($existing -notmatch [regex]::Escape($end)) { throw 'Found an incomplete SAM-managed MCP block in config.toml; repair it manually before reinstalling.' }
    $updated = [regex]::Replace($existing, $pattern, [Environment]::NewLine)
    $updated = $updated.TrimEnd() + [Environment]::NewLine + [Environment]::NewLine + $block + [Environment]::NewLine
} else {
    $updated = $existing.TrimEnd()
    if ($updated) { $updated += [Environment]::NewLine + [Environment]::NewLine }
    $updated += $block + [Environment]::NewLine
}
[System.IO.File]::WriteAllText($CodexConfigPath, $updated, [System.Text.UTF8Encoding]::new($false))
Write-Host 'SAM GitHub bridge installed.' -ForegroundColor Green
Write-Host "Workspace roots: $WorkspaceRoot"
Write-Host "Codex MCP config: $CodexConfigPath"
Write-Host 'Servers: github (all GitHub MCP toolsets), sam_local (local Git/worktree), builder_upt (local builds, when installed).'
Write-Host 'Restart the configured VHS Agent-compatible MCP host or Codex, then inspect the MCP server list.'
