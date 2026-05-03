#!/usr/bin/env bash
set -e

echo ""
echo " Building SNI Finder for Linux..."
echo ""

pip3 install pyinstaller flask pywebview --quiet

pyinstaller \
  --name "sni-finder" \
  --onefile \
  --noconsole \
  --add-data "web:web" \
  --add-data "server.py:." \
  --hidden-import flask \
  --hidden-import webview \
  app/main.py

echo ""
echo " Done! Binary is at dist/sni-finder"
