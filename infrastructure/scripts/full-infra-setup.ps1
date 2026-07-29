param(
    [switch]$SkipBuild,
    [switch]$SkipDataset,
    [switch]$SkipSeed,
    [switch]$SkipIngest,
    [switch]$SkipSmokeTest,
    [int]$MaxWaitSeconds = 300
)

$ErrorActionPreference = "Stop"
$ProgressPreference = "SilentlyContinue"

function Write-Step {
    param([string]$Message)
    Write-Host ""
    Write-Host "==> $Message" -ForegroundColor Cyan
}

function Write-Tip {
    param([string]$Message)
    Write-Host "[tip] $Message" -ForegroundColor Yellow
}

function Stop-WithTips {
    param(
        [string]$Message,
        [string[]]$Tips
    )

    Write-Host ""
    Write-Host "ERROR: $Message" -ForegroundColor Red
    foreach ($tip in $Tips) {
        Write-Tip $tip
    }
    throw $Message
}

function Test-CommandAvailable {
    param([string]$Name)
    $cmd = Get-Command $Name -ErrorAction SilentlyContinue
    if ($null -eq $cmd) {
        Stop-WithTips "Required command '$Name' is not available." @(
            "Install Docker Desktop and reopen PowerShell.",
            "Run: winget install --id Docker.DockerDesktop -e"
        )
    }
}

function Test-RepoRoot {
    if (-not (Test-Path "docker-compose.yml")) {
        Stop-WithTips "Run this script from repository root (docker-compose.yml not found)." @(
            "Expected location: blockbusters-lbg-hack2026 folder.",
            "Run: cd D:\CloudJourney\projects\blockbusters-lbg-hack2026"
        )
    }
}

function Test-EnvFile {
    if (Test-Path ".env") {
        return
    }
    if (Test-Path ".env.example") {
        Copy-Item ".env.example" ".env"
        Write-Tip "Created .env from .env.example"
        return
    }

    Stop-WithTips ".env is missing and .env.example was not found." @(
        "Pull latest repository changes.",
        "Create .env manually with at least FABRIC_GATEWAY_URL and DATABASE_URL defaults."
    )
}

function Show-AiKeyStatus {
    $envText = Get-Content ".env" -Raw
    $match = [regex]::Match($envText, "(?m)^\s*GEMINI_API_KEY\s*=\s*(.+)$")
    if ($match.Success -and $match.Groups[1].Value.Trim().Length -gt 0) {
        Write-Tip "GEMINI_API_KEY detected. AI narratives enabled."
    }
    else {
        Write-Tip "GEMINI_API_KEY not set. This is OK: deterministic template narratives will be used."
    }
}

function Invoke-Checked {
    param(
        [scriptblock]$Action,
        [string]$ErrorMessage,
        [string[]]$Tips
    )

    & $Action
    if ($LASTEXITCODE -ne 0) {
        Stop-WithTips $ErrorMessage $Tips
    }
}

function Wait-ForHttpJson {
    param(
        [string]$Url,
        [scriptblock]$Predicate,
        [string]$Name,
        [int]$TimeoutSeconds
    )

    $deadline = (Get-Date).AddSeconds($TimeoutSeconds)
    while ((Get-Date) -lt $deadline) {
        try {
            $response = Invoke-RestMethod -Uri $Url -Method Get -TimeoutSec 5
            if (& $Predicate $response) {
                Write-Host "$Name is ready at $Url" -ForegroundColor Green
                return
            }
        }
        catch {
            # Keep waiting.
        }
        Start-Sleep -Seconds 2
    }

    Stop-WithTips "$Name did not become ready in time." @(
        "Check logs: docker compose logs --tail=150 $Name",
        "Check service state: docker compose ps",
        "If first run, allow more time and rerun this script with -MaxWaitSeconds 600"
    )
}

function Test-RequiredServicesRunning {
    $running = docker compose ps --services --status running
    if ($LASTEXITCODE -ne 0) {
        Stop-WithTips "Could not read docker compose service status." @(
            "Run: docker compose ps",
            "Check Docker Desktop is running"
        )
    }

    $required = @("fabric-network", "fabric-gateway", "postgres", "redis", "backend", "frontend")
    $missing = @()

    foreach ($service in $required) {
        if ($running -notcontains $service) {
            $missing += $service
        }
    }

    if ($missing.Count -gt 0) {
        Stop-WithTips "Required services are not running: $($missing -join ', ')" @(
            "Run: docker compose up -d --build",
            "Inspect failing services: docker compose logs --tail=200 fabric-network fabric-gateway backend frontend",
            "If fabric-gateway build fails on alpine, rebuild it without cache: docker compose build --no-cache fabric-gateway"
        )
    }
}

function Start-DatasetStep {
    if ($SkipDataset) {
        Write-Tip "Skipping enterprise dataset generation"
        return
    }

    Write-Step "Generating enterprise dataset"
    docker compose exec backend python -m app.scripts.generate_enterprise_dataset --anchor 2026-07-25
    if ($LASTEXITCODE -eq 0) {
        return
    }

    Write-Tip "Dataset generation failed. Checking whether existing sample_data can be used..."

    docker compose exec backend sh -lc "test -f /app/sample_data/scenarios/transactions.json -o -f /sample_data/scenarios/transactions.json"
    if ($LASTEXITCODE -eq 0) {
        Write-Tip "Found existing scenarios file in container. Continuing with seed/ingest using existing sample_data."
        return
    }

    Stop-WithTips "Failed to generate enterprise dataset and no scenarios file was found in the container." @(
        "Check backend logs: docker compose logs --tail=200 backend",
        "Verify backend container is running: docker compose ps",
        "Ensure sample_data/scenarios/transactions.json exists in repo"
    )
}

function Start-SeedStep {
    if ($SkipSeed) {
        Write-Tip "Skipping Fabric seed"
        return
    }

    Write-Step "Seeding Hyperledger Fabric (wallets + transactions)"
    Invoke-Checked {
        docker compose exec backend python -m app.scripts.seed_fabric
    } "Failed to seed Fabric." @(
        "Fabric gateway health: curl http://localhost:3001/health",
        "Microfab health: curl http://localhost:8080/ak/api/v1/health",
        "Gateway logs: docker compose logs --tail=200 fabric-gateway",
        "Network logs: docker compose logs --tail=200 fabric-network"
    )
}

function Start-IngestStep {
    if ($SkipIngest) {
        Write-Tip "Skipping warehouse ingestion"
        return
    }

    Write-Step "Ingesting to warehouse (rules + risk scoring)"
    Invoke-Checked {
        docker compose exec backend python -m app.scripts.ingest_warehouse
    } "Failed to ingest warehouse data." @(
        "Check backend logs: docker compose logs --tail=250 backend",
        "Check postgres health: docker compose exec postgres pg_isready -U postgres -d bti"
    )
}

function Start-SmokeTestStep {
    if ($SkipSmokeTest) {
        Write-Tip "Skipping smoke tests"
        return
    }

    Write-Step "Running smoke test"
    Invoke-Checked {
        powershell -NoProfile -ExecutionPolicy Bypass -File infrastructure/scripts/smoke-test.ps1
    } "Smoke test failed." @(
        "Run script directly for full output: powershell -ExecutionPolicy Bypass -File infrastructure/scripts/smoke-test.ps1",
        "Check compose logs: docker compose logs --tail=250"
    )
}

Write-Step "Preflight checks"
Test-CommandAvailable "docker"
Test-RepoRoot
Test-EnvFile
Show-AiKeyStatus

Write-Step "Checking Docker daemon"
Invoke-Checked {
    docker info *> $null
} "Docker daemon is not running." @(
    "Start Docker Desktop and wait for Engine running.",
    "If WSL2 backend is enabled, make sure WSL is healthy: wsl --status"
)

Write-Step "Starting containers"
if ($SkipBuild) {
    Invoke-Checked {
        docker compose up -d
    } "Failed to start containers." @(
        "Run: docker compose ps",
        "Check logs: docker compose logs --tail=200",
        "If image mismatch is suspected, rerun without -SkipBuild"
    )
}
else {
    Invoke-Checked {
        docker compose up -d --build
    } "Failed to build/start containers." @(
        "Check logs: docker compose logs --tail=200 fabric-gateway fabric-network backend frontend",
        "If frontend build fails because Node is missing on host: use Docker path only (this script already does).",
        "If fabric-gateway build fails, rebuild gateway: docker compose build --no-cache fabric-gateway"
    )
}

Write-Step "Validating running services"
Test-RequiredServicesRunning

Write-Step "Waiting for Fabric network and gateway"
Wait-ForHttpJson -Url "http://localhost:8080/ak/api/v1/health" -Predicate { param($r) return $r -ne $null } -Name "fabric-network" -TimeoutSeconds $MaxWaitSeconds
Wait-ForHttpJson -Url "http://localhost:3001/health" -Predicate { param($r) return ($r.status -eq "ok" -and $r.connected -eq $true) } -Name "fabric-gateway" -TimeoutSeconds $MaxWaitSeconds

Write-Step "Waiting for backend and frontend"
Wait-ForHttpJson -Url "http://localhost:8000/api/health" -Predicate { param($r) return ($r.status -eq "ok" -or $r.status -eq "healthy") } -Name "backend" -TimeoutSeconds $MaxWaitSeconds
Wait-ForHttpJson -Url "http://localhost:3000" -Predicate { param($r) return $r -ne $null } -Name "frontend" -TimeoutSeconds $MaxWaitSeconds

Start-DatasetStep
Start-SeedStep
Start-IngestStep
Start-SmokeTestStep

Write-Host ""
Write-Host "Infrastructure setup completed successfully." -ForegroundColor Green
Write-Host "Frontend : http://localhost:3000"
Write-Host "Backend  : http://localhost:8000"
Write-Host "API docs : http://localhost:8000/docs"
Write-Host ""
Write-Host "Try these demo hashes in dashboard search:" -ForegroundColor Cyan
Write-Host "- 0xseed002"
Write-Host "- 0xseed004"
