@echo off
title SNI Finder — Windows Build
echo.
echo  Building SNI Finder for Windows...
echo.

pip install pyinstaller flask pywebview --quiet

pyinstaller ^
  --name "SNI-Finder" ^
  --onefile ^
  --noconsole ^
  --add-data "web;web" ^
  --add-data "server.py;." ^
  --icon "build\icon.ico" ^
  --hidden-import flask ^
  --hidden-import webview ^
  --hidden-import engineio ^
  --hidden-import clr_loader ^
  app\main.py

echo.
echo  Done! Executable is in dist\SNI-Finder.exe
pause
