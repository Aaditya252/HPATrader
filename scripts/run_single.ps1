# Run API gateway only (quick test without full stack)
$Root = Split-Path -Parent $PSScriptRoot
Set-Location $Root
$env:PYTHONPATH = "$Root\libs"
& "$Root\.venv\Scripts\Activate.ps1" 2>$null
python -m uvicorn app:app --app-dir "$Root\services\api-gateway" --host 127.0.0.1 --port 8080 --reload
