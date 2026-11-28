# Basira one-shot setup for Windows (PowerShell). Run from the basira folder:
#   powershell -ExecutionPolicy Bypass -File .\setup_windows.ps1
$ErrorActionPreference = "Stop"
if (Get-Command py -ErrorAction SilentlyContinue) { $py = "py" } else { $py = "python" }
Write-Host "== Python ==" ; & $py --version
if (-not (Test-Path .venv)) { & $py -m venv .venv }
.\.venv\Scripts\python.exe -m pip install --upgrade pip -q
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Write-Host "== Selftest ==" ; .\.venv\Scripts\python.exe selftest.py
Write-Host "== Sample sheet ==" ; .\.venv\Scripts\python.exe tools\make_sample.py
Write-Host "== Cameras ==" ; .\.venv\Scripts\python.exe tools\camera_check.py --list
Write-Host ""
Write-Host "Next: print sheets\sample_circuit.sheet.png at 100%, then:"
Write-Host "  .\.venv\Scripts\python.exe tracker.py --sheet sample_circuit --source 0"
