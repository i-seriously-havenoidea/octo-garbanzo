@echo off
chcp 65001 >nul 2>&1
title SNI Finder

echo.
echo  +------------------------------------------+
echo  ^|        SNI Finder -- Starting            ^|
echo  +------------------------------------------+
echo.

:: Check Python
python --version >nul 2>&1
if errorlevel 1 (
    echo  [ERROR] Python not found.
    echo.
    echo  Download Python 3.11 from:
    echo  https://www.python.org/ftp/python/3.11.9/python-3.11.9-amd64.exe
    echo.
    echo  During install: check "Add Python to PATH"
    echo.
    pause
    exit /b 1
)

for /f "tokens=*" %%i in ('python --version 2^>^&1') do echo  [OK] %%i found
echo.

:: Install deps -- prefer offline wheels in deps\ folder, fall back to pip
echo  Installing dependencies...
echo.

set DEPS_DIR=%~dp0deps

:: Check if deps folder has wheels
dir /b "%DEPS_DIR%\*.whl" >nul 2>&1
if %errorlevel% == 0 (
    echo  [OFFLINE] Found local wheels in deps\ -- installing without internet.
    pip install --no-index --find-links="%DEPS_DIR%" flask pywebview
) else (
    echo  [ONLINE] No local wheels found -- downloading from internet.
    echo  Tip: run deps\DOWNLOAD_DEPS.bat on a PC with internet first
    echo  to make this work fully offline.
    echo.
    pip install flask pywebview --quiet --disable-pip-version-check
)

if errorlevel 1 (
    echo.
    echo  [ERROR] Dependency install failed.
    echo  See README.md for manual install instructions.
    echo.
    pause
    exit /b 1
)

echo.
echo  [OK] Dependencies ready.
echo  Opening SNI Finder at http://localhost:7474
echo.
echo  A browser window should open automatically.
echo  If not, open http://localhost:7474 manually.
echo.
echo  Press Ctrl+C to stop the server.
echo.

python app\main.py

echo.
echo  Server stopped.
pause
