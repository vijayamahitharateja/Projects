Write-Host "=====================================================================" -ForegroundColor Cyan
Write-Host " Smart Resume Screener - Quick Start Launcher" -ForegroundColor Cyan
Write-Host "=====================================================================" -ForegroundColor Cyan

Set-Location -Path $PSScriptRoot

Write-Host "`n[1/2] Installing required packages..." -ForegroundColor Yellow
python -m pip install -r requirements.txt

if ($LASTEXITCODE -eq 0) {
    Write-Host "`n[2/2] Launching Smart Resume Screener on http://localhost:8000 ..." -ForegroundColor Green
    python run_app.py
} else {
    Write-Host "`n[ERROR] Package installation failed. Please check your Python environment." -ForegroundColor Red
}
