@echo off
cd /d "%~dp0"
echo === TESTS === > push_log.txt
.\.venv\Scripts\python.exe selftest.py >> push_log.txt 2>&1
.\.venv\Scripts\python.exe tools\make_sample_graph.py >> push_log.txt 2>&1
.\.venv\Scripts\python.exe tools\smoke_test.py >> push_log.txt 2>&1
echo === GIT === >> push_log.txt
git add -A >> push_log.txt 2>&1
git -c user.name="Ameer Khalili" -c user.email="ameer4k@users.noreply.github.com" commit -m "GUI control panel (Basira.bat): setup, diagrams, run, evidence; review draws line elements" >> push_log.txt 2>&1
git push >> push_log.txt 2>&1
git log --oneline -3 >> push_log.txt 2>&1
git status --short >> push_log.txt 2>&1
echo ALLDONE >> push_log.txt
