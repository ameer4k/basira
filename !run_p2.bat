@echo off
cd /d "%~dp0"
powershell -NoProfile -Command "Get-CimInstance Win32_Process | Where-Object { $_.ProcessId -ne $PID -and $_.Name -like 'python*' -and $_.CommandLine -match 'check_gemini|eval_annotation|eval_brain' } | ForEach-Object { Stop-Process -Id $_.ProcessId -Force }"
set PYTHONUNBUFFERED=1
echo === GEMINI CHECK === > p2_run.txt
.\.venv\Scripts\python.exe tools\check_gemini.py >> p2_run.txt 2>&1
echo === EVAL ANNOTATION v2 === >> p2_run.txt
.\.venv\Scripts\python.exe tools\eval_annotation.py >> p2_run.txt 2>&1
echo === EVAL BRAIN default === >> p2_run.txt
.\.venv\Scripts\python.exe tools\eval_brain.py >> p2_run.txt 2>&1
echo === EVAL BRAIN lite === >> p2_run.txt
.\.venv\Scripts\python.exe tools\eval_brain.py --model gemini-3.5-flash-lite >> p2_run.txt 2>&1
echo ALLDONE >> p2_run.txt
