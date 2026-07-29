$ErrorActionPreference = "Stop"

function Wait-ForHealth {
    param(
        [string]$Url,
        [int]$MaxAttempts = 30,
        [int]$SleepSeconds = 2
    )

    for ($i = 1; $i -le $MaxAttempts; $i++) {
        try {
            $response = Invoke-RestMethod -Uri $Url -Method Get
            if ($response.status -eq "ok") {
                Write-Host "Health check succeeded on attempt $i"
                return
            }
        }
        catch {
            # continue retrying
        }
        Write-Host "Waiting for service health... attempt $i/$MaxAttempts"
        Start-Sleep -Seconds $SleepSeconds
    }

    throw "Service did not become healthy in time"
}

Write-Host "Restarting backend service..."
docker compose restart backend
if ($LASTEXITCODE -ne 0) {
    throw "Failed to restart backend"
}

Wait-ForHealth -Url "http://localhost:8000/api/health"

Write-Host "Running post-restart lookup check..."
$lookup = Invoke-RestMethod -Uri "http://localhost:8000/api/transactions/0xseed001" -Method Get
if ($lookup.hash -ne "0xseed001") {
    throw "Post-restart lookup returned unexpected hash"
}

Write-Host "RESTART CHECK PASSED"
