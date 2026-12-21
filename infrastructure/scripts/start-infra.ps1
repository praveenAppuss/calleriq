# Start PostgreSQL and Redis via Docker Compose
# Run from the CallerIQ repository root in PowerShell.

if (-not (Get-Command docker -ErrorAction SilentlyContinue)) {
    Write-Error "Docker is not installed or not available in PATH. Install Docker Desktop to run PostgreSQL and Redis containers."
    exit 1
}

if (-not (Test-Path ".env")) {
    Copy-Item ".env.example" ".env"
    Write-Host "Created .env from .env.example. Update placeholder secrets before using in shared environments."
}

docker compose up -d postgres redis
docker compose ps
