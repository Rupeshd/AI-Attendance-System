$ErrorActionPreference = "Stop"

$ProjectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $ProjectRoot

$venvPython = Join-Path $ProjectRoot "venv\Scripts\python.exe"

if (-not (Test-Path $venvPython)) {
    Write-Host "Project is not installed yet." -ForegroundColor Yellow
    Write-Host "Running setup..." -ForegroundColor Cyan
    & "$ProjectRoot\setup.ps1"

    if (-not (Test-Path $venvPython)) {
        Write-Host "Setup failed." -ForegroundColor Red
        exit 1
    }
}

Write-Host ""
Write-Host "Starting AI Attendance System..." -ForegroundColor Cyan
Write-Host ""

& $venvPython app.py