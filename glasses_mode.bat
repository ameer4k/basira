@echo off
cd /d "%~dp0"
REM Glasses mode: WhatsApp video call from the glasses -> screen capture -> Basira voice back into the call
REM Usage: glasses_mode.bat [sheet_name]   (default sample_circuit)
set SHEET=%1
if "%SHEET%"=="" set SHEET=sample_circuit
if not exist cache\region.txt (
  echo Drag a box over the WhatsApp call video, then press ENTER
  .\.venv\Scripts\python.exe tools\pick_region.py
)
set DEV=
if exist cache\audio_device.txt set /p DEV=<cache\audio_device.txt
if "%DEV%"=="" (
  .\.venv\Scripts\python.exe tracker.py --sheet %SHEET% --source screen
) else (
  .\.venv\Scripts\python.exe tracker.py --sheet %SHEET% --source screen --audio-device "%DEV%"
)
