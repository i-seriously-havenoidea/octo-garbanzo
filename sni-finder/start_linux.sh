#!/usr/bin/env bash
set -e

echo ""
echo " ╔══════════════════════════════════════════╗"
echo " ║         SNI Finder — Starting            ║"
echo " ╚══════════════════════════════════════════╝"
echo ""

# Check Python
if ! command -v python3 &>/dev/null; then
    echo " [ERROR] python3 not found. Install it via your package manager."
    exit 1
fi

# Install deps if needed
echo " Checking dependencies..."
python3 -m pip install flask pywebview --quiet --disable-pip-version-check 2>/dev/null || \
python3 -m pip install flask pywebview --quiet --disable-pip-version-check --break-system-packages 2>/dev/null || true

echo " Starting..."
echo ""
python3 app/main.py
