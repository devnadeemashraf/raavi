# Installs everything that is missing, builds the interface when it changed, and starts the app.
$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
$url = 'http://127.0.0.1:7870'

function Install-Tool([string]$Command, [string]$Package) {
    if (Get-Command $Command -ErrorAction SilentlyContinue) { return }
    Write-Host "Installing $Package"
    winget install --id $Package --exact --silent --accept-source-agreements --accept-package-agreements
    $env:Path = [Environment]::GetEnvironmentVariable('Path', 'Machine') + ';' +
        [Environment]::GetEnvironmentVariable('Path', 'User')
    if (-not (Get-Command $Command -ErrorAction SilentlyContinue)) {
        throw "$Package was installed, but Windows does not see it yet. Run start.bat again."
    }
}

function Invoke-Checked([scriptblock]$Step) {
    & $Step
    if ($LASTEXITCODE -ne 0) { throw "This step failed: $Step" }
}

function Test-App {
    try { [bool](Invoke-RestMethod "$url/api/status" -TimeoutSec 2) } catch { $false }
}

if (Test-App) { Start-Process $url; exit }

Install-Tool uv astral-sh.uv
Invoke-Checked { uv sync --quiet --no-dev }

$built = Get-Item frontend\dist\index.html -ErrorAction SilentlyContinue
$sources = Get-ChildItem frontend\src, frontend\index.html, frontend\package-lock.json -Recurse -File
if (-not $built -or ($sources | Where-Object LastWriteTime -gt $built.LastWriteTime)) {
    Install-Tool npm OpenJS.NodeJS.LTS
    Push-Location frontend
    Invoke-Checked { npm ci --no-fund --no-audit }
    Invoke-Checked { npm run build }
    Pop-Location
}

Write-Host 'Starting Raavi. Close this window to stop it.'
$browser = Start-Job {
    foreach ($attempt in 1..120) {
        try { Invoke-RestMethod "$using:url/api/status" -TimeoutSec 2 | Out-Null; break }
        catch { Start-Sleep 1 }
    }
    Start-Process $using:url
}
try { Invoke-Checked { uv run --no-sync python -m backend.server } }
finally { $browser | Remove-Job -Force }
