#!/usr/bin/env bash
set -euo pipefail

echo "[build_macos] This script must run on macOS runner."
echo "[build_macos] Building app bundle with PyInstaller..."

pyinstaller --clean --noconfirm --name coursework-agent --windowed packaging/pyinstaller.spec

echo "[build_macos] Done. Check dist/ for .app bundle."
