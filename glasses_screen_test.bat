@echo off
cd /d "%~dp0"
REM Glasses test without a printer: show the sheet on the right side of the screen, then run glasses mode.
start "sheet" /min .\.venv\Scripts\python.exe tools\show_sheet.py sample_circuit
timeout /t 2 >nul
start "basira" /min .\.venv\Scripts\python.exe tracker.py --sheet sample_circuit --source screen
