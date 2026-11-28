@echo off
cd /d "%~dp0"
REM Glasses test without a printer: show the sheet on the right side of the screen, then run glasses mode
REM (same audio setup as glasses_mode.bat: Stereo Mix both ways, call muted except while listening, open hand to ask).
start "sheet" /min .\.venv\Scripts\python.exe tools\show_sheet.py sample_circuit
timeout /t 2 >nul
start "basira" /min .\.venv\Scripts\python.exe tracker.py --sheet sample_circuit --source screen --mic "Stereo Mix" --palm-ask --duck-call --converse
