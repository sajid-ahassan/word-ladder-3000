@echo off
if not "%~1"=="run" (
  cmd /k ""%~f0" run"
  exit /b
)
cd /d "%~dp0"
call audio_work\venv\Scripts\activate.bat
python make_audio.py --finish
echo.
echo  Finished. Tell Claude: audio done.
