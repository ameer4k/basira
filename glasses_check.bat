@echo off
cd /d "%~dp0"
.\.venv\Scripts\python.exe audio.py --list > glasses_check_log.txt 2>&1
echo ---- >> glasses_check_log.txt
.\.venv\Scripts\python.exe tools\screen_check.py >> glasses_check_log.txt 2>&1
echo EXIT %ERRORLEVEL% >> glasses_check_log.txt
