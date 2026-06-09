# Build React Pump Radar
$Root = Split-Path -Parent $PSScriptRoot
Set-Location "$Root\ui\pump-radar-app"
if (-not (Test-Path "node_modules")) {
    npm install
}
npm run build
Write-Host "Built -> ui/pump-radar-app/dist (served at http://127.0.0.1:8080/)"
