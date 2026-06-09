# Start Redis via Docker Compose
$Root = Split-Path -Parent $PSScriptRoot
Set-Location $Root
docker compose up -d redis
if ($LASTEXITCODE -eq 0) {
    Write-Host "Redis running on localhost:6379"
} else {
    Write-Host "Docker not available — set USE_REDIS=false or install Redis locally"
}
