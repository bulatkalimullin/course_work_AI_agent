#!/usr/bin/env bash
set -euo pipefail

APP_NAME="coursework-agent"
VERSION="${VERSION:-0.1.0}"
ARCH="${ARCH:-amd64}"
STAGE_DIR="build/deb-stage"

echo "[build_deb] Building Linux binary via PyInstaller..."
pyinstaller --clean --noconfirm packaging/pyinstaller.spec

echo "[build_deb] Preparing Debian package layout..."
rm -rf "${STAGE_DIR}"
mkdir -p "${STAGE_DIR}/usr/local/bin"
cp "dist/${APP_NAME}" "${STAGE_DIR}/usr/local/bin/${APP_NAME}"

if command -v fpm >/dev/null 2>&1; then
  echo "[build_deb] Packaging with fpm..."
  fpm -s dir -t deb -n "${APP_NAME}" -v "${VERSION}" --architecture "${ARCH}" -C "${STAGE_DIR}" .
else
  echo "[build_deb] fpm is not installed. Install fpm to create .deb package."
  echo "[build_deb] Binary is available at dist/${APP_NAME}"
fi
