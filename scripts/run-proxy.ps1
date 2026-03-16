# Run the Google Workspace proxy API on port 8081.
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root
$venv = Join-Path $root ".venv"
if (-not (Test-Path $venv)) {
    Write-Host "Creating .venv..."
    python -m venv $venv
}
& (Join-Path $venv "Scripts\Activate.ps1")
pip install -q -r requirements.txt
Write-Host "Starting proxy on http://127.0.0.1:8081 (use X-API-KEY header)"
uvicorn main:app --reload --host 0.0.0.0 --port 8081
