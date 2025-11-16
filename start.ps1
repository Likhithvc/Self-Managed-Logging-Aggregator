# AI-Driven Log Aggregator Startup Script
# This script activates the virtual environment and starts the application

Write-Host "=" -NoNewline -ForegroundColor Cyan
Write-Host "============================================================" -ForegroundColor Cyan
Write-Host "  AI-Driven Log Aggregator - Startup" -ForegroundColor Green
Write-Host "============================================================" -ForegroundColor Cyan

# Check if virtual environment exists
if (-not (Test-Path "venv\Scripts\Activate.ps1")) {
    Write-Host "✗ Virtual environment not found!" -ForegroundColor Red
    Write-Host "  Please run: python -m venv venv" -ForegroundColor Yellow
    Write-Host "  Then run: .\venv\Scripts\Activate.ps1" -ForegroundColor Yellow
    Write-Host "  And install dependencies: pip install -r requirements.txt" -ForegroundColor Yellow
    exit 1
}

# Activate virtual environment
Write-Host "Activating virtual environment..." -ForegroundColor Yellow
& ".\venv\Scripts\Activate.ps1"

# Check if .env file exists, if not copy from example
if (-not (Test-Path ".env")) {
    Write-Host "Creating .env file from template..." -ForegroundColor Yellow
    Copy-Item ".env.example" ".env"
    Write-Host "✓ .env file created. You can customize it before running." -ForegroundColor Green
}

# Create necessary directories
$directories = @("logs", "data", "models", "backups")
foreach ($dir in $directories) {
    if (-not (Test-Path $dir)) {
        New-Item -ItemType Directory -Path $dir -Force | Out-Null
        Write-Host "✓ Created directory: $dir/" -ForegroundColor Green
    }
}

Write-Host ""
Write-Host "Starting AI-Driven Log Aggregator..." -ForegroundColor Green
Write-Host "Press Ctrl+C to stop" -ForegroundColor Yellow
Write-Host ""

# Start the application using module form to ensure package imports resolve
python -m src.main
