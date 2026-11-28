@echo off
cd /d "%~dp0"
echo Running Basira smoke test...
.\.venv\Scripts\python.exe tools\smoke_test.py --camera 0 > smoke_log.txt 2>&1
echo EXIT %ERRORLEVEL% >> smoke_log.txt
type smoke_log.txt
timeout /t 6
