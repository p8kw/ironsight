@echo off
title IronSight
cd /d "%~dp0"
where py >nul 2>nul
if errorlevel 1 (
  echo Python 3.10 or newer is required: https://www.python.org/downloads/
  pause
  exit /b 1
)
if not exist ".venv\Scripts\python.exe" (
  echo Installing the library. This happens once.
  py -3 -m venv .venv
)
".venv\Scripts\python.exe" -c "import colorama" 2>nul
if errorlevel 1 ".venv\Scripts\python.exe" -m pip install --quiet --disable-pip-version-check -r requirements.txt
if errorlevel 1 (
  echo The library could not be installed. Check your connection and try again.
  pause
  exit /b 1
)
cls
".venv\Scripts\python.exe" ironsight.py %*
pause
