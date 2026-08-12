# start.ps1 — sets up and launches both the backend and frontend.
# Run this from inside the NSYA-html-fixed folder (double-click it, or
# right-click -> Run with PowerShell, or run: .\start.ps1)
#
# It figures out its own folder automatically, so it does not matter
# where you extracted the zip or which folder you were in when you
# launched it.

$ErrorActionPreference = "Stop"

$root    = $PSScriptRoot
$backend = Join-Path $root "backend"
$frontend = Join-Path $root "nsya-frontend"

Write-Host "Project root: $root"

if (-not (Test-Path (Join-Path $backend "app\main.py"))) {
    Write-Host ""
    Write-Host "ERROR: Could not find backend\app\main.py under:" -ForegroundColor Red
    Write-Host "  $backend" -ForegroundColor Red
    Write-Host "This script must live directly inside the NSYA-html-fixed folder" -ForegroundColor Red
    Write-Host "(the one that directly contains 'backend' and 'nsya-frontend')." -ForegroundColor Red
    Write-Host ""
    Write-Host "Folders found here instead:"
    Get-ChildItem -Path $root -Directory | ForEach-Object { Write-Host "  $($_.Name)" }
    Read-Host "Press Enter to exit"
    exit 1
}

# --- Backend: create venv + install deps (only if not already done) ---
$venvPython = Join-Path $backend ".venv\Scripts\python.exe"

if (-not (Test-Path $venvPython)) {
    Write-Host "Setting up backend virtual environment (first run only)..."
    Push-Location $backend
    python -m venv .venv
    if (-not (Test-Path $venvPython)) {
        Write-Host "ERROR: 'python' did not create a virtual environment. Trying 'py' instead..." -ForegroundColor Yellow
        py -m venv .venv
    }
    Pop-Location
}

if (-not (Test-Path $venvPython)) {
    Write-Host "ERROR: Could not create a virtual environment. Is Python installed and on PATH?" -ForegroundColor Red
    Write-Host "Check with: python --version  (or) py --version" -ForegroundColor Red
    Read-Host "Press Enter to exit"
    exit 1
}

Write-Host "Installing backend dependencies (safe to skip if already installed)..."
& $venvPython -m pip install -q --upgrade pip

# CPU-only PyTorch first, before the rest of requirements — see the
# matching comment in backend/run.sh for why. sentence-transformers (used
# for RAG retrieval) otherwise pulls a CUDA-enabled PyTorch build that adds
# multiple unnecessary gigabytes and can fail to import on a machine with
# no NVIDIA GPU. If this line fails, that's fine — RAG retrieval just won't
# be available; everything else in the app still works normally.
& $venvPython -m pip install -q torch --index-url https://download.pytorch.org/whl/cpu
if ($LASTEXITCODE -ne 0) {
    Write-Host "  (CPU-only torch install skipped/failed - RAG retrieval will be unavailable, everything else still works)" -ForegroundColor Yellow
}

& $venvPython -m pip install -q -r (Join-Path $backend "requirements.txt")

New-Item -ItemType Directory -Force -Path (Join-Path $backend "uploads") | Out-Null

# --- Launch backend in its own window ---
Write-Host "Starting backend on http://127.0.0.1:8000 ..."
Start-Process powershell -ArgumentList @(
    "-NoExit",
    "-Command",
    "cd '$backend'; & '$venvPython' -m uvicorn app.main:app --host 127.0.0.1 --port 8000"
)

# --- Launch frontend in its own window ---
Write-Host "Starting frontend on http://127.0.0.1:5500 ..."
Start-Process powershell -ArgumentList @(
    "-NoExit",
    "-Command",
    "cd '$frontend'; python -m http.server 5500"
)

Start-Sleep -Seconds 3
Write-Host ""
Write-Host "Both servers are starting in separate windows." -ForegroundColor Green
Write-Host "Backend:  http://127.0.0.1:8000/health  (should show status ok)"
Write-Host "Frontend: http://127.0.0.1:5500          (open this one in your browser)"
Write-Host ""
Write-Host "Leave both new windows open while you use the app."
Read-Host "Press Enter to close this window"
