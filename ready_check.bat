@echo off
cd /d "%~dp0"
REM One-click "is this laptop ready for the demo?" (run after every git pull). Needs internet once for --fill.
echo ==== 1/4 sample sheets ====
.\.venv\Scripts\python.exe tools\make_sample.py
.\.venv\Scripts\python.exe tools\make_sample_graph.py
echo.
echo ==== 2/4 selftest (page tracking maths) ====
.\.venv\Scripts\python.exe selftest.py
echo.
echo ==== 3/4 learning modes in the real tracker loop (quiz, why, tour, graph sound) ====
.\.venv\Scripts\python.exe tools\learn_test.py
echo.
echo ==== 4/4 cache every sentence for Wi-Fi off (needs internet now) ====
.\.venv\Scripts\python.exe tools\offline_check.py --fill
echo.
echo Expect: SELFTEST PASSED, LEARN TEST PASSED, READY FOR WI-FI OFF.
echo (Hand model missing? Run phone_mode.bat or camera check once while online, then run this again.)
pause
