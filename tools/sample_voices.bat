@echo off
if not "%~1"=="run" (
  cmd /k ""%~f0" run"
  exit /b
)
cd /d "%~dp0"
call audio_work\venv\Scripts\activate.bat
python make_audio.py --sample
echo.
if exist samples start "" explorer samples
echo  Listen to the 4 files: bf_emma (woman, current), bm_george, bm_lewis, bm_fable (men).
echo  Then tell Claude which one you like.
