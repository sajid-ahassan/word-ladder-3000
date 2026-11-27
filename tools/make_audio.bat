@echo off
title Word Ladder audio maker
cd /d "%~dp0"
echo.
echo  Word Ladder 3000 - making British audio. Keep this window open.
echo  You can stop any time (close the window) and run this file again later.
echo.
where python >nul 2>nul
if errorlevel 1 (
  echo Python was not found. Open "Anaconda Prompt", then run:  python make_audio.py
  pause
  exit /b 1
)
if not exist audio_work mkdir audio_work
if not exist audio_work\venv (
  echo Setting up (first time only)...
  python -m venv audio_work\venv
)
call audio_work\venv\Scripts\activate.bat
python -m pip install --quiet --upgrade pip
python -m pip install --quiet kokoro-onnx soundfile numpy imageio-ffmpeg
if errorlevel 1 (
  echo.
  echo Install failed. Please take a screenshot of this window and send it to Claude.
  pause
  exit /b 1
)
python make_audio.py
echo.
pause
