$ErrorActionPreference = "Stop"

Write-Host "Starting Finance Tracker deployment..."

if (-not (Test-Path ".env")) {
    Write-Host "ERROR: .env file not found."
    Write-Host "Create .env using .env.example."
    exit 1
}

docker compose up -d --build

if ($LASTEXITCODE -ne 0) {
    Write-Host "Deployment failed."
    exit $LASTEXITCODE
}

Write-Host "Application started successfully."

docker compose ps