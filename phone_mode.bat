@echo off
cd /d "%~dp0"
REM Phone camera mode: DroidCam over Wi-Fi (no USB, no PC client needed).
REM Usage: phone_mode.bat [sheet]   (default sample_circuit)
REM  1) Install "DroidCam" (Dev47Apps) on the phone, open it, keep it on the camera screen.
REM  2) Phone and laptop on the SAME Wi-Fi, or connect the laptop to the phone's hotspot.
REM  3) Type the "WiFi IP" the app shows (e.g. 192.168.1.23). It is remembered in cache\phone_ip.txt.
REM  Close the DroidCam page in any browser first: the app serves only one viewer at a time.
set SHEET=%1
if "%SHEET%"=="" set SHEET=sample_circuit
set IP=
if exist cache\phone_ip.txt set /p IP=<cache\phone_ip.txt
echo.
echo Phone IP from the DroidCam app. Press ENTER to keep: %IP%
set /p IP=IP: 
if "%IP%"=="" (
  echo No IP given.
  pause
  exit /b 1
)
if not exist cache mkdir cache
>cache\phone_ip.txt echo %IP%
echo.
echo  [1] Camera check first: corner markers + fingertip. Press Q to close it, then Basira starts.
echo  [2] Start Basira now on sheet %SHEET%
choice /c 12 /n /m "Choose 1 or 2: "
if errorlevel 2 (
  .\.venv\Scripts\python.exe tracker.py --sheet %SHEET% --source droid:%IP%
) else (
  .\.venv\Scripts\python.exe tools\camera_check.py --source droid:%IP%
  .\.venv\Scripts\python.exe tracker.py --sheet %SHEET% --source droid:%IP%
)
pause
