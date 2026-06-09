# Quant Trading OS — full stack (Phases 1-7)
$Root = Split-Path -Parent $PSScriptRoot
Set-Location $Root

if (-not (Test-Path ".venv")) { python -m venv .venv }
& "$Root\.venv\Scripts\Activate.ps1"
pip install -e ".[dev]" -q

$env:PYTHONPATH = "$Root\libs"
$env:USE_REDIS = "true"
$env:USE_KAFKA = "true"
$env:KAFKA_BOOTSTRAP = "localhost:19092"
$env:FEED_MODE = "dexscreener"
$env:AUTO_TRADE_ENABLED = "true"

Write-Host "Docker: Redis + Redpanda..."
docker compose up -d redis redpanda 2>$null
Start-Sleep -Seconds 5

if (Test-Path "$Root\ui\pump-radar-app\package.json") {
    if (-not (Test-Path "$Root\ui\pump-radar-app\dist")) {
        Write-Host "Building React UI (first time)..."
        & "$Root\scripts\build_ui.ps1" 2>$null
    }
}

$services = @(
    @{ Dir = "services\pump-readiness"; Port = 8001 },
    @{ Dir = "services\timing-engine"; Port = 8002 },
    @{ Dir = "services\token-safety"; Port = 8003 },
    @{ Dir = "services\mock-feed"; Port = 8004 },
    @{ Dir = "services\pre-trade"; Port = 8005 },
    @{ Dir = "services\chain-ingest-dexscreener"; Port = 8006 },
    @{ Dir = "services\ml-inference"; Port = 8007 },
    @{ Dir = "services\dex-executor"; Port = 8008 },
    @{ Dir = "services\api-gateway"; Port = 8080 }
)

$procs = @()
foreach ($svc in $services) {
    Write-Host "  -> $($svc.Dir) :$($svc.Port)"
    $p = Start-Process -FilePath "python" -ArgumentList @(
        "-m", "uvicorn", "app:app", "--app-dir", (Join-Path $Root $svc.Dir),
        "--host", "127.0.0.1", "--port", "$($svc.Port)"
    ) -PassThru -WorkingDirectory $Root -WindowStyle Hidden
    $procs += $p
}

Start-Sleep -Seconds 6
Write-Host ""
Write-Host "=== Quant Trading OS (all phases) ==="
Write-Host "Dashboard:  http://127.0.0.1:8080/"
Write-Host "API docs:   http://127.0.0.1:8080/docs"
Write-Host "Portfolio:  http://127.0.0.1:8080/portfolio"
Write-Host "ML:         http://127.0.0.1:8007/health"
Write-Host ""

try {
    $h = Invoke-RestMethod -Uri "http://127.0.0.1:8080/health"
    Write-Host "store=$($h.store) kafka=$($h.kafka) auto_trade=$($h.auto_trade) ui=$($h.ui)"
    Invoke-RestMethod -Uri "http://127.0.0.1:8080/feed/start?source=dexscreener" -Method POST | Out-Null
    Write-Host "DexScreener feed started."
} catch {
    Write-Host "Warmup: POST http://127.0.0.1:8080/feed/start?source=dexscreener"
}

Write-Host "Press Enter to stop..."
Read-Host | Out-Null
$procs | ForEach-Object { Stop-Process -Id $_.Id -Force -ErrorAction SilentlyContinue }
