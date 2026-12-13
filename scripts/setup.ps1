#requires -Version 5.1
<#
.SYNOPSIS
    Prepare a local SilentCut development environment on Windows.

.DESCRIPTION
    Creates .venv, installs runtime and development dependencies, and verifies
    that FFmpeg and FFprobe can be resolved. Does not download binaries.

.EXAMPLE
    powershell -ExecutionPolicy Bypass -File scripts\setup.ps1
#>
[CmdletBinding()]
param()

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

$RepoRoot = Split-Path -Parent $PSScriptRoot
$VenvDir = Join-Path $RepoRoot ".venv"
$VenvPython = Join-Path $VenvDir "Scripts\python.exe"
$Requirements = Join-Path $RepoRoot "requirements-dev.txt"

function Write-Step([string]$Message) {
    Write-Host "==> $Message" -ForegroundColor Cyan
}

function Write-WarningLine([string]$Message) {
    Write-Host "WARNING: $Message" -ForegroundColor Yellow
}

if (-not (Test-Path -LiteralPath $Requirements)) {
    throw "requirements-dev.txt not found at $Requirements"
}

Write-Step "Checking Python 3.11+"
$PythonCommand = $null
$PythonPrefix = @()

if (Get-Command py -ErrorAction SilentlyContinue) {
    $candidate = & py -3 --version 2>$null
    if ($LASTEXITCODE -eq 0 -and $candidate) {
        $PythonCommand = "py"
        $PythonPrefix = @("-3")
    }
}
if (-not $PythonCommand -and (Get-Command python -ErrorAction SilentlyContinue)) {
    $PythonCommand = "python"
}

if (-not $PythonCommand) {
    throw "Python not found. Install Python 3.11+ from https://www.python.org/downloads/windows/ and enable 'Add python.exe to PATH'."
}

$versionText = & $PythonCommand @PythonPrefix -c "import sys; print(f'{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}')"
if ($LASTEXITCODE -ne 0) {
    throw "Python could not be executed."
}
$version = [version]$versionText.Trim()
if ($version -lt [version]"3.11") {
    throw "Python $versionText found, but SilentCut requires Python 3.11 or newer."
}
Write-Host "    Python $versionText"

if (-not (Test-Path -LiteralPath $VenvPython)) {
    Write-Step "Creating virtual environment at .venv"
    & $PythonCommand @PythonPrefix -m venv $VenvDir
    if ($LASTEXITCODE -ne 0) {
        throw "Could not create the virtual environment."
    }
}
else {
    Write-Host "    Reusing existing .venv"
}

Write-Step "Installing dependencies from requirements-dev.txt"
& $VenvPython -m pip install --disable-pip-version-check -r $Requirements
if ($LASTEXITCODE -ne 0) {
    throw "Dependency installation failed."
}

Write-Step "Checking FFmpeg and FFprobe"
$probeScript = @"
from app.infrastructure.ffmpeg.binary_paths import resolve_ffmpeg_path, resolve_ffprobe_path
print(resolve_ffmpeg_path())
print(resolve_ffprobe_path())
"@
Push-Location $RepoRoot
try {
    $previousPreference = $ErrorActionPreference
    $ErrorActionPreference = "Continue"
    $paths = & $VenvPython -c $probeScript 2>&1
    $resolved = $LASTEXITCODE -eq 0
    $ErrorActionPreference = $previousPreference
}
finally {
    Pop-Location
}

if ($resolved) {
    Write-Host "    FFmpeg:  $($paths[0])"
    Write-Host "    FFprobe: $($paths[1])"
}
else {
    Write-WarningLine "FFmpeg/FFprobe were not found."
    Write-Host "    Place the binaries at:"
    Write-Host "      resources\ffmpeg\ffmpeg.exe"
    Write-Host "      resources\ffprobe\ffprobe.exe"
    Write-Host "    Or add both to PATH, or set SILENTCUT_FFMPEG_PATH and SILENTCUT_FFPROBE_PATH."
    Write-Host "    See README.md -> Installation and setup -> Step 4."
}

Write-Host ""
Write-Host "Next steps:"
Write-Host "  .venv\Scripts\Activate.ps1"
Write-Host "  python -m app.main"
Write-Host "  pytest -q"
Write-Host "  python scripts\build.py"

if (-not $resolved) {
    exit 1
}
