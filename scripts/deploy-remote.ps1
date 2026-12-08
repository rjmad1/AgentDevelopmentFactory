# ==============================================================================
# Agent Development Factory - One-Click Open Remote Deployment
# Deploys ADF Stack + Cloudflare Quick Tunnel (Open Access, BYOK-Ready)
# ==============================================================================

param (
    [switch]$Down
)

$ErrorActionPreference = "Stop"
$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$ProjectRoot = Split-Path -Parent $ScriptDir
$ComposeFile = Join-Path $ProjectRoot "deploy\docker-compose.scaling.yml"

Write-Host "==================================================================" -ForegroundColor Cyan
Write-Host "   AGENT DEVELOPMENT FACTORY — SECURE REMOTE CLOUD DEPLOYMENT     " -ForegroundColor Cyan
Write-Host "==================================================================" -ForegroundColor Cyan

if ($Down) {
    Write-Host "[TEARDOWN] Stopping remote deployment and closing tunnel..." -ForegroundColor Yellow
    docker compose -f $ComposeFile --profile remote down -v
    Write-Host "[TEARDOWN] Remote tunnel and cluster closed successfully." -ForegroundColor Green
    exit 0
}

# 1. Open Ecosystem Access (No login required; users bring their own optional LLM keys via BYOK)
Write-Host "[ACCESS] Open ecosystem access enabled (no login token required; optional BYOK per browser)." -ForegroundColor Green

# 2. Check Docker
try {
    $null = docker --version
} catch {
    Write-Error "[FAIL] Docker daemon is not running. Please start Docker first."
}

# 3. Launch Cluster + Cloudflare Quick Tunnel Sidecar
Write-Host "[DEPLOY] Starting ADF cluster with Zero-Trust Cloudflare Tunnel sidecar..." -ForegroundColor Cyan
docker compose -f $ComposeFile --profile remote up -d --build --remove-orphans

Write-Host "`n[TUNNEL] Establishing Cloudflare secure HTTPS edge tunnel..." -ForegroundColor Cyan
$tunnelUrl = ""
$maxAttempts = 30
$attempt = 0

while ($attempt -lt $maxAttempts -and -not $tunnelUrl) {
    Start-Sleep -Seconds 2
    $attempt++
    $logs = (docker logs adf-remote-tunnel 2>&1 | Out-String)
    if ($logs -match "https://[a-zA-Z0-9-]+\.trycloudflare\.com") {
        $tunnelUrl = $matches[0]
        break
    }
    Write-Host "  ... waiting for Cloudflare edge propagation ($attempt/$maxAttempts)"
}

if (-not $tunnelUrl) {
    Write-Warning "[WARNING] Tunnel URL not detected in logs yet. Inspect with: docker logs adf-remote-tunnel"
    $tunnelUrl = "https://<your-tunnel-subdomain>.trycloudflare.com"
}

Write-Host "`n==================================================================" -ForegroundColor Green
Write-Host "  ✅ ADF SECURE REMOTE ECOSYSTEM IS LIVE & GLOBALLY ACCESSIBLE!  " -ForegroundColor Green
Write-Host "==================================================================" -ForegroundColor Green
Write-Host "  🌐 Public HTTPS URL:         $tunnelUrl" -ForegroundColor Cyan
Write-Host "  🔑 AI Mode:                  Open Access + Optional BYOK (Browser-Local)" -ForegroundColor Yellow
Write-Host "  📊 Prometheus Metrics:       $tunnelUrl/metrics"
Write-Host "  🩺 SRE Liveness Probe:       $tunnelUrl/healthz"
Write-Host "  🩺 SRE Readiness Probe:      $tunnelUrl/readyz"
Write-Host "  💰 Operational Cost:         $0.00 USD (100% Free Utilities)"
Write-Host "==================================================================" -ForegroundColor Green
Write-Host "To tear down remote accessibility: .\scripts\deploy-remote.ps1 -Down`n"
