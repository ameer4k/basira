@echo off
cd /d "%~dp0"
echo Running Basira setup, this takes a few minutes...
powershell -NoProfile -ExecutionPolicy Bypass -File setup_windows.ps1 > setup_log.txt 2>&1
echo EXIT %ERRORLEVEL% >> setup_log.txt
type setup_log.txt
timeout /t 8
