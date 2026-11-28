@echo off
cd /d "%~dp0"
REM One-click validation of the new version on this laptop (needs internet). Output: validate_log.txt
echo Validating Basira... (about 2 minutes)
(
echo ==== 1/5 install new packages
.\.venv\Scripts\python.exe -m pip install -q -r requirements.txt
echo ==== 2/5 Gemini key + models
.\.venv\Scripts\python.exe tools\check_gemini.py
echo ==== 3/5 offline tests
.\.venv\Scripts\python.exe selftest.py
.\.venv\Scripts\python.exe tools\learn_test.py
.\.venv\Scripts\python.exe tools\look_test.py
echo ==== 4/5 LIVE look mode with Gemini
.\.venv\Scripts\python.exe tools\look_live_test.py
echo ==== 5/5 audio devices
.\.venv\Scripts\python.exe -c "import sounddevice as sd; [print(i, d['name'], '| in', d['max_input_channels'], '| out', d['max_output_channels']) for i, d in enumerate(sd.query_devices()) if 'stereo mix' in d['name'].lower() or d['max_output_channels']]"
.\.venv\Scripts\python.exe -c "import pycaw.pycaw; print('pycaw OK (echo control available)')"
echo ==== DONE
) > validate_log.txt 2>&1
type validate_log.txt | findstr /C:"PASSED" /C:"FAILED" /C:"Key OK" /C:"Saved to .env" /C:"pycaw" /C:"DONE"
timeout /t 15
