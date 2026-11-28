@echo off
cd /d "%~dp0"
REM 1) In Google AI Studio (aistudio.google.com/apikey) click the copy icon next to your key.
REM 2) Double-click this file. The key is saved to .env (never committed) and checked.
powershell -NoProfile -ExecutionPolicy Bypass -File tools\set_gemini_key.ps1 > gemini_check_log.txt 2>&1
if errorlevel 1 (type gemini_check_log.txt & timeout /t 10 & exit /b 1)
.\.venv\Scripts\python.exe tools\check_gemini.py >> gemini_check_log.txt 2>&1
type gemini_check_log.txt
timeout /t 10
