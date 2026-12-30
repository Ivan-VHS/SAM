$ErrorActionPreference = 'Stop'
$gh = Get-Command gh -ErrorAction SilentlyContinue
if (-not $gh) { throw 'GitHub CLI (gh) is required. Install it and run: gh auth login --web' }
$docker = Get-Command docker -ErrorAction SilentlyContinue
if (-not $docker) { throw 'Docker is required for the official GitHub MCP server. Install Docker Desktop and start it.' }
$token = (& $gh.Source auth token --hostname github.com 2>$null | Out-String).Trim()
if ($LASTEXITCODE -ne 0 -or [string]::IsNullOrWhiteSpace($token)) {
    throw 'GitHub CLI is not authenticated. Run: gh auth login --hostname github.com --git-protocol https --web'
}
# Keep credentials out of files and command-line arguments. Docker receives the
# token through the process environment; the parent environment is cleared on exit.
$env:GITHUB_PERSONAL_ACCESS_TOKEN = $token
$token = $null
$env:GITHUB_TOOLSETS = 'all'
try {
    & $docker.Source run --pull=missing -i --rm -e GITHUB_PERSONAL_ACCESS_TOKEN -e GITHUB_TOOLSETS ghcr.io/github/github-mcp-server
    exit $LASTEXITCODE
}
finally {
    Remove-Item Env:GITHUB_PERSONAL_ACCESS_TOKEN -ErrorAction SilentlyContinue
    Remove-Item Env:GITHUB_TOOLSETS -ErrorAction SilentlyContinue
}
