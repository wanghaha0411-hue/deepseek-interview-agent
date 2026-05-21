param(
    [int]$Port = 8000,
    [switch]$NoBrowser
)

$ErrorActionPreference = "Stop"
[Console]::OutputEncoding = [System.Text.UTF8Encoding]::new()

$ProjectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location -LiteralPath $ProjectRoot

function Write-Step($Message) {
    Write-Host ""
    Write-Host "==> $Message" -ForegroundColor Cyan
}

function Test-PortInUse($PortNumber) {
    try {
        $connections = Get-NetTCPConnection -LocalPort $PortNumber -State Listen -ErrorAction SilentlyContinue
        return [bool]$connections
    } catch {
        return $false
    }
}

Write-Host "DeepSeek Interview Agent launcher" -ForegroundColor Green
Write-Host "Project: $ProjectRoot"

Write-Step "Checking project directory"
if (-not (Test-Path -LiteralPath (Join-Path $ProjectRoot "main.py"))) {
    throw "main.py was not found. Make sure this script is in the gpt-researcher project root."
}

Write-Step "Checking .env"
$envPath = Join-Path $ProjectRoot ".env"
if (-not (Test-Path -LiteralPath $envPath)) {
    Write-Host ".env was not found. Copy .env.example to .env and fill in DeepSeek settings first." -ForegroundColor Yellow
} else {
    Write-Host ".env found"
}

Write-Step "Preparing runtime directories"
foreach ($dir in @("outputs", "data", "my-docs", "logs")) {
    $path = Join-Path $ProjectRoot $dir
    if (-not (Test-Path -LiteralPath $path)) {
        New-Item -ItemType Directory -Path $path | Out-Null
    }
}

Write-Step "Checking Python virtual environment"
$venvPython = Join-Path $ProjectRoot ".venv\Scripts\python.exe"
if (-not (Test-Path -LiteralPath $venvPython)) {
    Write-Host ".venv was not found. Creating virtual environment..." -ForegroundColor Yellow
    $pythonCmd = Get-Command python -ErrorAction SilentlyContinue
    if (-not $pythonCmd) {
        throw "python command was not found. Install Python 3.10/3.11 first."
    }
    & python -m venv ".venv"
}

if (-not (Test-Path -LiteralPath $venvPython)) {
    throw "Virtual environment setup failed: $venvPython does not exist."
}

Write-Step "Checking core dependencies"
& $venvPython -c "import fastapi, uvicorn, dotenv" 2>$null
if ($LASTEXITCODE -ne 0) {
    Write-Host "Core dependencies are missing. Installing requirements.txt. This can take a while on first run." -ForegroundColor Yellow
    & $venvPython -m pip install -r requirements.txt
    if ($LASTEXITCODE -ne 0) {
        throw "Dependency installation failed. Check network access or requirements.txt."
    }
}

Write-Step "Selecting an available port"
$selectedPort = $Port
while (Test-PortInUse $selectedPort) {
    Write-Host "Port $selectedPort is already in use. Trying the next port..." -ForegroundColor Yellow
    $selectedPort += 1
    if ($selectedPort -gt ($Port + 20)) {
        throw "No available port found. Try manually: .\start_agent.ps1 -Port 8010"
    }
}

$url = "http://127.0.0.1:$selectedPort/"
Write-Step "Starting server"
Write-Host "URL: $url" -ForegroundColor Green
Write-Host "Stop: press Ctrl + C in this window" -ForegroundColor Yellow
Write-Host ""

if (-not $NoBrowser) {
    try {
        Start-Process $url
    } catch {
        Write-Host "Could not open browser automatically. Open manually: $url" -ForegroundColor Yellow
    }
}

& $venvPython -m uvicorn main:app --host 127.0.0.1 --port $selectedPort
