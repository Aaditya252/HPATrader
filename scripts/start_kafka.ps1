# Start Redpanda (Kafka-compatible) via Docker Compose
$Root = Split-Path -Parent $PSScriptRoot
Set-Location $Root
docker compose up -d redpanda
if ($LASTEXITCODE -eq 0) {
    Write-Host "Redpanda Kafka API: localhost:19092"
    Write-Host "Topics auto-create on first publish."
} else {
    Write-Host "Docker required for Redpanda"
}
