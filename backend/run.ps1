param(
    [switch]$SkipInstall,
    [switch]$SkipSeed
)

$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

if (-not (Test-Path ".venv")) {
    python -m venv .venv
}

if (-not $SkipInstall) {
    .\.venv\Scripts\python.exe -m pip install -r requirements.txt
}

if (-not $SkipSeed) {
    .\.venv\Scripts\python.exe scripts\seed.py
}

.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8000
