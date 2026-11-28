@echo off
cd /d "%~dp0"
echo === GEMINI CHECK === > p2_log.txt
.\.venv\Scripts\python.exe tools\check_gemini.py >> p2_log.txt 2>&1
echo === EVAL ANNOTATION === >> p2_log.txt
.\.venv\Scripts\python.exe tools\eval_annotation.py >> p2_log.txt 2>&1
echo === EVAL BRAIN === >> p2_log.txt
.\.venv\Scripts\python.exe tools\eval_brain.py >> p2_log.txt 2>&1
echo === GIT === >> p2_log.txt
git add -A >> p2_log.txt 2>&1
git -c user.name="Ameer Khalili" -c user.email="ameer4k@users.noreply.github.com" commit -m "P2: key setup, model check, evaluation tools + results, AI ethics doc" >> p2_log.txt 2>&1
git push >> p2_log.txt 2>&1
git log --oneline -2 >> p2_log.txt 2>&1
echo ALLDONE >> p2_log.txt
