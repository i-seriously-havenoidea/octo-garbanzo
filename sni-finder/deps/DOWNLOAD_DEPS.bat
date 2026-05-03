@echo off
chcp 65001 >nul 2>&1
title SNI Finder -- Download Dependencies

echo.
echo  +------------------------------------------+
echo  ^|   SNI Finder -- Downloading Dependencies ^|
echo  ^|   Run this ONCE on a PC with internet    ^|
echo  +------------------------------------------+
echo.
echo  This will download all required packages into
echo  this folder so the tool works offline.
echo.

python --version >nul 2>&1
if errorlevel 1 (
    echo  [ERROR] Python not found.
    echo  Install from: https://python.org/downloads
    pause
    exit /b 1
)

echo  Downloading packages for Windows (64-bit)...
echo.

pip download flask pywebview --dest "%~dp0" --platform win_amd64 --python-version 310 --only-binary=:all: --quiet
pip download flask pywebview --dest "%~dp0" --quiet

echo.
echo  [OK] Done! deps\ folder is now populated.
echo  You can now copy the whole sni-finder folder
echo  to any PC -- no internet needed to install.
echo.
pause
