@echo off
cd /d "%~dp0"
if not exist "%~dp0requirements.txt" (
  echo.
  echo   ROcat's files aren't next to this script.
  echo   You probably opened it from inside the zip. Right-click ROcat.zip, choose
  echo   "Extract All...", then run this script from the extracted rocat folder.
  echo.
  pause & exit /b 1
)
where python >nul 2>nul || (echo Python 3.10+ is required: https://www.python.org/downloads/ & pause & exit /b)
if not exist ".deps-ok" (
  echo Installing dependencies...
  python tools\install_deps.py requirements.txt || (pause & exit /b)
  echo ok> .deps-ok
)
start "" pythonw run.py
