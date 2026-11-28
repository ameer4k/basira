@echo off
cd /d "%~dp0"
REM Glasses mode: WhatsApp video call from the glasses -> screen capture -> Basira.
REM Basira finds the call video on screen by itself (--region auto): put the call FULL SCREEN for the sharpest view
REM (WhatsApp Web: the expand button at the bottom right of the call). Moving or resizing the call is fine.
REM Audio both ways through Windows "Stereo Mix" (Sound settings > Recording > Stereo Mix enabled):
REM   WhatsApp microphone = Stereo Mix  -> the glasses hear Basira.
REM   Basira microphone   = Stereo Mix  -> Basira hears the student through the glasses mic.
REM   --duck-call: Basira keeps the call muted on the laptop except while listening -> no echo.
REM   --palm-ask : hold an OPEN HAND up to ask, lower it to send (hands-free). SPACE also works.
REM   --converse : after each answer Basira listens again by itself; just keep talking. Silence ends it.
REM Do NOT use "Mute site" in the browser: Basira mutes/unmutes the call itself.
REM Usage: glasses_mode.bat [sheet_name]   (default sample_circuit; any prepared sheet is recognised anyway)
set SHEET=%1
if "%SHEET%"=="" set SHEET=sample_circuit
set DEV=
if exist cache\audio_device.txt set /p DEV=<cache\audio_device.txt
if "%DEV%"=="" (
  .\.venv\Scripts\python.exe tracker.py --sheet %SHEET% --source screen --region auto --mic "Stereo Mix" --palm-ask --duck-call --converse
) else (
  .\.venv\Scripts\python.exe tracker.py --sheet %SHEET% --source screen --region auto --mic "Stereo Mix" --palm-ask --duck-call --converse --audio-device "%DEV%"
)
