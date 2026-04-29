#!/usr/bin/env bash
set -euo pipefail

echo "[build_exe] This script must run on Windows runner."
echo "[build_exe] Building coursework-agent.exe with PyInstaller..."

pyinstaller --clean --noconfirm packaging/pyinstaller.spec

echo "[build_exe] Done. Output in dist/."
