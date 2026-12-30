
Write-Host "Building EDXSO application..."

docker compose config --quiet

if ($LASTEXITCODE -ne 0) {
    Write-Error "Invalid Docker Compose configuration."
    exit 1
}

docker compose build

if ($LASTEXITCODE -ne 0) {
    Write-Error "Docker image build failed."
    exit 1
}

Write-Host "Starting services..."

docker compose up -d

if ($LASTEXITCODE -ne 0) {
    Write-Error "Deployment failed."
    exit 1
}

docker compose ps

Write-Host "Deployment command completed."
