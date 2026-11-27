@echo off
rem Keep this window open no matter what happens.
if not "%~1"=="run" (
  cmd /k ""%~f0" run"
  exit /b
)
chcp 65001 >nul
title Word Ladder audio maker (setup)
cd /d "%~dp0"
echo.
echo  Word Ladder 3000 - making British audio.
echo  This will open 4 worker windows. Leave them open until they say DONE.
echo  You can close them any time and run this file again later (nothing is lost).
echo.

set "PY="
for %%P in ("py -3" "python") do (
  if not defined PY (
    %%~P --version >nul 2>nul && set "PY=%%~P"
  )
)
if not defined PY if exist "%USERPROFILE%\anaconda3\python.exe" set "PY=%USERPROFILE%\anaconda3\python.exe"
if not defined PY if exist "C:\ProgramData\anaconda3\python.exe" set "PY=C:\ProgramData\anaconda3\python.exe"
if not defined PY if exist "%USERPROFILE%\miniconda3\python.exe" set "PY=%USERPROFILE%\miniconda3\python.exe"
if not defined PY (
  echo  Python was not found on this PC.
  goto :end
)
if not exist audio_work mkdir audio_work
if not exist audio_work\venv\Scripts\activate.bat (
  echo  Setting up (first time only)...
  "%PY%" -m venv audio_work\venv
)
if not exist audio_work\venv\Scripts\activate.bat (
  echo  Could not create the Python environment. Send a screenshot of this window to Claude.
  goto :end
)
call audio_work\venv\Scripts\activate.bat
python -m pip install --quiet --upgrade pip
python -m pip install --quiet kokoro-onnx soundfile numpy imageio-ffmpeg
if errorlevel 1 (
  echo  Install failed. Send a screenshot of this window to Claude.
  goto :end
)
rem Download the model once, before the workers start
python -c "import make_audio as m; m.download(m.MODEL); m.download(m.VOICES)"
for /l %%i in (0,1,3) do (
  start "Audio worker %%i" cmd /k "cd /d %~dp0 && call audio_work\venv\Scripts\activate.bat && python make_audio.py --part %%i/4"
)
echo.
echo  4 worker windows are running. When all 4 say DONE, run finish_audio.bat
:end
echo.
