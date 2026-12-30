
param(
    [Parameter(Mandatory=$true)]
    [string]$PreviousImage
)

Write-Host "Rolling back API and worker..."

docker compose build api worker

if ($LASTEXITCODE -ne 0) {
    Write-Error "Build failed."
    exit 1
}

docker compose up -d --no-deps api worker

docker compose ps

Write-Host "Rollback command completed."
