$ErrorActionPreference = "Stop"

$BackendDir = Split-Path -Parent $PSScriptRoot
Set-Location $BackendDir

if (-not (Test-Path ".venv")) {
    Write-Host "Creating isolated Python virtual environment in .venv..."
    python -m venv .venv
}

$VenvPython = Join-Path $BackendDir ".venv\Scripts\python.exe"
& $VenvPython -m pip install --upgrade pip
& $VenvPython -m pip install -r requirements.txt

if (-not (Test-Path ".env")) {
    Copy-Item ".env.example" ".env"
    Write-Host "Created .env from .env.example."
}

Write-Host "Backend environment setup complete."
