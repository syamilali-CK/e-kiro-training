# Smoke check for the e-Faraid dev environment (PowerShell).
# Mirrors scripts/smoke-check.sh: same checks, output strings and exit codes.
# Exit 0 when all checks pass, 1 otherwise. Works from any working directory.

$Root = Split-Path -Parent $PSScriptRoot

# Check 1: Docker with Compose v2 is available.
$dockerOk = $false
if (Get-Command docker -ErrorAction SilentlyContinue) {
    docker compose version *> $null
    if ($LASTEXITCODE -eq 0) { $dockerOk = $true }
}
if (-not $dockerOk) {
    Write-Output 'FAIL: Docker is available'
    exit 1
}
Write-Output 'OK: Docker is available'

# Check 2: .env exists.
if (-not (Test-Path -LiteralPath (Join-Path $Root '.env') -PathType Leaf)) {
    Write-Output 'FAIL: .env file exists'
    Write-Output 'Copy .env.example to .env and run again.'
    exit 1
}
Write-Output 'OK: .env file exists'

# Check 3: the Compose stack starts.
docker compose --project-directory $Root up -d
if ($LASTEXITCODE -ne 0) {
    Write-Output 'FAIL: Compose stack starts'
    exit 1
}
Write-Output 'OK: Compose stack starts'

# Check 4: poll health every 2 s for up to 60 s.
$stopwatch = [System.Diagnostics.Stopwatch]::StartNew()
while ($stopwatch.Elapsed.TotalSeconds -lt 60) {
    $id = (docker compose --project-directory $Root ps -q db 2>$null | Select-Object -First 1)
    if ($LASTEXITCODE -eq 0 -and $id) {
        $status = (docker inspect -f '{{.State.Health.Status}}' $id 2>$null | Select-Object -First 1)
        if ($LASTEXITCODE -eq 0 -and $status -eq 'healthy') {
            Write-Output 'OK: PostgreSQL is healthy'
            exit 0
        }
    }
    Start-Sleep -Seconds 2
}

Write-Output 'FAIL: PostgreSQL is healthy'
exit 1
