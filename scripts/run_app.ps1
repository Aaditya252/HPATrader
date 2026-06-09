# Single-command app launcher (works without Docker)
$Root = Split-Path -Parent $PSScriptRoot
Set-Location $Root

if (-not (Test-Path ".venv")) { python -m venv .venv }
& "$Root\.venv\Scripts\Activate.ps1"
pip install -e ".[dev]" -q 2>$null

$env:PYTHONPATH = "$Root\libs"
$env:USE_REDIS = "false"
$env:USE_KAFKA = "false"
$env:AUTO_TRADE_ENABLED = "true"

# Helper services (pipeline calls these over HTTP)
$helpers = @(
  @{ Dir = "services\token-safety"; Port = 8003 },
  @{ Dir = "services\pre-trade"; Port = 8005 },
  @{ Dir = "services\ml-inference"; Port = 8007 }
)
foreach ($h in $helpers) {
  Start-Process -FilePath "$Root\.venv\Scripts\python.exe" -ArgumentList @(
    "-m", "uvicorn", "app:app", "--app-dir", (Join-Path $Root $h.Dir),
    "--host", "127.0.0.1", "--port", $h.Port
  ) -WorkingDirectory $Root -WindowStyle Hidden
}

Start-Sleep -Seconds 2
Write-Host ""
Write-Host "Starting Quant Trading OS..."
Write-Host "  Dashboard: http://127.0.0.1:8080/"
Write-Host "  API docs:  http://127.0.0.1:8080/docs"
Write-Host "  (Ctrl+C to stop)"
Write-Host ""

& "$Root\.venv\Scripts\python.exe" -m uvicorn app:app `
  --app-dir "$Root\services\api-gateway" `
  --host 127.0.0.1 --port 8080
