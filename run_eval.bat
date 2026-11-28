@echo off
cd /d "%~dp0"
echo Running P2 evaluations (annotation accuracy + voice questions)...
.\.venv\Scripts\python.exe tools\eval_annotation.py > eval_log.txt 2>&1
echo ==== >> eval_log.txt
.\.venv\Scripts\python.exe tools\eval_brain.py >> eval_log.txt 2>&1
echo EXIT %ERRORLEVEL% >> eval_log.txt
type eval_log.txt
timeout /t 10
