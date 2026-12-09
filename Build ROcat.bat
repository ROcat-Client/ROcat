@echo off
setlocal
title Building ROcat
cd /d "%~dp0"
if not exist "%~dp0requirements.txt" (
  echo.
  echo   ROcat's files aren't next to this script.
  echo   You probably opened it from inside the zip. Right-click ROcat.zip, choose
  echo   "Extract All...", then run this script from the extracted rocat folder.
  echo.
  pause & exit /b 1
)

echo.
echo   ROcat builder
echo   -------------
echo   Makes dist\ROcat-Setup.exe (installer) and dist\ROcat\ROcat.exe
echo.

where python >nul 2>nul || (
  echo Python 3.10+ is needed. Get it from https://www.python.org/downloads/
  echo Tick "Add python.exe to PATH" during setup, then run this again.
  pause & exit /b 1
)

echo [1/3] Installing build tools...
python tools\install_deps.py requirements.txt pyinstaller || (pause & exit /b 1)

echo [2/3] Building ROcat.exe...
python -m PyInstaller --noconfirm --clean --windowed --name ROcat ^
  --icon "%CD%\assets\ROcat.ico" ^
  --version-file "%CD%\build\version_info.txt" ^
  --add-data "%CD%\ui;ui" ^
  --distpath "%CD%\dist" --workpath "%CD%\build\work" --specpath "%CD%\build" ^
  "%CD%\run.py" || (pause & exit /b 1)

echo [3/3] Making the installer...
set "ISCC="
if exist "%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe" set "ISCC=%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe"
if exist "%ProgramFiles%\Inno Setup 6\ISCC.exe" set "ISCC=%ProgramFiles%\Inno Setup 6\ISCC.exe"
if exist "%LocalAppData%\Programs\Inno Setup 6\ISCC.exe" set "ISCC=%LocalAppData%\Programs\Inno Setup 6\ISCC.exe"
if not defined ISCC (
  echo Inno Setup isn't installed. Installing it with winget...
  winget install --id JRSoftware.InnoSetup -e --silent --accept-package-agreements --accept-source-agreements >nul 2>nul
  if exist "%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe" set "ISCC=%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe"
  if exist "%LocalAppData%\Programs\Inno Setup 6\ISCC.exe" set "ISCC=%LocalAppData%\Programs\Inno Setup 6\ISCC.exe"
)
if defined ISCC (
  "%ISCC%" /Q "build\installer.iss" || (pause & exit /b 1)
  powershell -NoProfile -Command "(Get-FileHash -Algorithm SHA256 'dist\ROcat-Setup.exe').Hash.ToLower() + '  ROcat-Setup.exe' | Set-Content -Encoding ascii 'dist\ROcat-Setup.exe.sha256'"
  echo.
  echo   Done! Installer: dist\ROcat-Setup.exe  (plus ROcat-Setup.exe.sha256 for auto-update)
  explorer /select,"dist\ROcat-Setup.exe"
) else (
  echo.
  echo   ROcat.exe is ready in dist\ROcat\  (no installer: get Inno Setup from jrsoftware.org to make one)
  explorer "dist\ROcat"
)
echo.
pause
