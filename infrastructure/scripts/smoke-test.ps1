$ErrorActionPreference = "Stop"

function Wait-ForFrontend {
    param(
        [string]$Url,
        [int]$MaxAttempts = 8,
        [int]$SleepSeconds = 2
    )

    for ($i = 1; $i -le $MaxAttempts; $i++) {
        try {
            $response = Invoke-WebRequest -Uri $Url -Method Get -UseBasicParsing -TimeoutSec 8
            if ($response.StatusCode -eq 200) {
                return $response
            }
        }
        catch {
            # Frontend may still be warming up; retry.
        }

        Write-Host "Frontend not ready yet... attempt $i/$MaxAttempts"
        Start-Sleep -Seconds $SleepSeconds
    }

    throw "SMOKE TEST FAILED: Frontend is not reachable at $Url after $MaxAttempts attempts"
}

function Assert-True {
    param(
        [bool]$Condition,
        [string]$Message
    )

    if (-not $Condition) {
        throw "SMOKE TEST FAILED: $Message"
    }
}

Write-Host "[1/8] Checking Docker daemon..."
$dockerCmd = Get-Command docker -ErrorAction SilentlyContinue
Assert-True ($null -ne $dockerCmd) "Docker CLI is not installed or not available in PATH"

try {
    docker info *> $null
}
catch {
    throw "SMOKE TEST FAILED: Docker daemon is not running. Start Docker Desktop and retry."
}

Assert-True ($LASTEXITCODE -eq 0) "Docker daemon is not running"

Write-Host "[2/8] Checking compose services..."
$composePs = docker compose ps --format json
Assert-True ($LASTEXITCODE -eq 0) "docker compose ps failed"

Write-Host "[3/8] Checking backend health..."
$health = Invoke-RestMethod -Uri "http://localhost:8000/api/health" -Method Get
Assert-True ($health.status -eq "ok") "Backend health endpoint is not healthy"

Write-Host "[4/8] Running transaction lookup..."
$lookup = Invoke-RestMethod -Uri "http://localhost:8000/api/transactions/0xseed002" -Method Get
Assert-True ($lookup.risk_score -ge 40) "Expected high-risk score for seeded critical scenario"

Write-Host "[5/8] Validating narrative generation and cache behavior..."
$payload = @{ tx_hash = "0xseed002"; audience = "compliance_officer" } | ConvertTo-Json
$headers = @{ "Content-Type" = "application/json" }

$n1 = Invoke-RestMethod -Uri "http://localhost:8000/api/narratives" -Method Post -Body $payload -Headers $headers
Assert-True (($n1.PSObject.Properties.Name -contains "cached")) "First narrative call did not return cache metadata"

$n2 = Invoke-RestMethod -Uri "http://localhost:8000/api/narratives" -Method Post -Body $payload -Headers $headers
Assert-True ($n2.cached -eq $true) "Second narrative call should be cached"

Write-Host "[6/8] Checking anomalies endpoint..."
$anomalies = Invoke-RestMethod -Uri "http://localhost:8000/api/anomalies" -Method Get
Assert-True ($anomalies.items.Count -ge 1) "Anomalies endpoint returned no items"

Write-Host "[7/8] Checking report endpoint..."
$report = Invoke-RestMethod -Uri "http://localhost:8000/api/reports/c001?days=30" -Method Get
Assert-True ($report.record_count -ge 1) "Report endpoint returned no records"

Write-Host "[8/8] Checking frontend reachability..."
$frontend = Wait-ForFrontend -Url "http://localhost:3000"
Assert-True ($frontend.StatusCode -eq 200) "Frontend is not reachable"

Write-Host "SMOKE TEST PASSED"
