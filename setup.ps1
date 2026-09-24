$ErrorActionPreference = "Stop"

Write-Host ""
Write-Host "========================================" -ForegroundColor Cyan
Write-Host " AI Attendance System - Setup" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""

$ProjectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $ProjectRoot

Write-Host "[1/8] Checking Python..." -ForegroundColor Yellow

try {
    $pythonVersion = python --version 2>&1
    Write-Host "Found: $pythonVersion" -ForegroundColor Green
}
catch {
    Write-Host "Python was not found." -ForegroundColor Red
    Write-Host "Install Python 3.9+ and run this setup again."
    exit 1
}

Write-Host ""
Write-Host "[2/8] Creating virtual environment..." -ForegroundColor Yellow

$venvPython = Join-Path $ProjectRoot "venv\Scripts\python.exe"

if (-not (Test-Path $venvPython)) {
    python -m venv venv
    Write-Host "Virtual environment created." -ForegroundColor Green
}
else {
    Write-Host "Virtual environment already exists." -ForegroundColor Green
}

Write-Host ""
Write-Host "[3/8] Installing Python packages..." -ForegroundColor Yellow

& $venvPython -m pip install --upgrade pip
& $venvPython -m pip install -r requirements.txt

Write-Host "Dependencies installed." -ForegroundColor Green

Write-Host ""
Write-Host "[4/8] Creating environment file..." -ForegroundColor Yellow

$envFile = Join-Path $ProjectRoot ".env"

if (-not (Test-Path $envFile)) {
    $secretKey = & $venvPython -c "import secrets; print(secrets.token_hex(32))"

    @"
SECRET_KEY=$secretKey
"@ | Set-Content -Path $envFile -Encoding UTF8

    Write-Host ".env created." -ForegroundColor Green
}
else {
    Write-Host ".env already exists." -ForegroundColor Green
}

Write-Host ""
Write-Host "[5/8] Creating project directories..." -ForegroundColor Yellow

$directories = @(
    "database",
    "camera",
    "camera\captured_images",
    "recognition",
    "recognition\known_faces"
)

foreach ($directory in $directories) {
    $path = Join-Path $ProjectRoot $directory

    if (-not (Test-Path $path)) {
        New-Item -ItemType Directory -Path $path -Force | Out-Null
    }
}

Write-Host "Directories ready." -ForegroundColor Green

Write-Host ""
Write-Host "[6/8] Initializing database..." -ForegroundColor Yellow

& $venvPython -m database.database

Write-Host "Database ready." -ForegroundColor Green

Write-Host ""
Write-Host "[7/8] Checking administrator account..." -ForegroundColor Yellow

$adminExists = & $venvPython -c @"
from database.database import get_user_by_username
user = get_user_by_username("admin")
print("YES" if user else "NO")
"@

$adminExists = $adminExists.Trim()

if ($adminExists -eq "NO") {

    Write-Host ""
    Write-Host "No administrator account exists." -ForegroundColor Yellow
    Write-Host "Create the first administrator account." -ForegroundColor Yellow
    Write-Host ""

    $adminUsername = Read-Host "Admin username"
    $adminPassword = Read-Host "Admin password" -AsSecureString

    $passwordPointer = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($adminPassword)

    try {
        $plainPassword = [Runtime.InteropServices.Marshal]::PtrToStringAuto($passwordPointer)
    }
    finally {
        [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($passwordPointer)
    }

    $env:INITIAL_ADMIN_USERNAME = $adminUsername
    $env:INITIAL_ADMIN_PASSWORD = $plainPassword

    & $venvPython -c @"
import os
from werkzeug.security import generate_password_hash
from database.database import create_user

username = os.environ["INITIAL_ADMIN_USERNAME"]
password = os.environ["INITIAL_ADMIN_PASSWORD"]

create_user(
    username,
    generate_password_hash(password),
    "admin"
)

print("Administrator account created.")
"@

    Remove-Item Env:INITIAL_ADMIN_USERNAME -ErrorAction SilentlyContinue
    Remove-Item Env:INITIAL_ADMIN_PASSWORD -ErrorAction SilentlyContinue
}
else {
    Write-Host "Administrator account already exists." -ForegroundColor Green
}

Write-Host ""
Write-Host "[8/8] Verifying application..." -ForegroundColor Yellow

& $venvPython -c "import app; print('Application import successful.')"

Write-Host ""
Write-Host "========================================" -ForegroundColor Green
Write-Host " Setup completed successfully!" -ForegroundColor Green
Write-Host "========================================" -ForegroundColor Green
Write-Host ""
Write-Host "Run the application with:" -ForegroundColor Cyan
Write-Host "    .\run.ps1" -ForegroundColor White
Write-Host ""