
Write-Host "EDXSO Assignment - Environment Setup"

if (-not (Test-Path ".env")) {
    Copy-Item ".env.example" ".env"
    Write-Host "Created .env from .env.example"
    Write-Host "Edit .env and configure your local password."
}
else {
    Write-Host ".env already exists."
}

Write-Host "Setup completed."
