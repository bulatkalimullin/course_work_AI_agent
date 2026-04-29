#!/usr/bin/env bash
set -euo pipefail

OS="$(uname -s)"

echo "[build_all] Detected OS: ${OS}"
case "${OS}" in
  Linux)
    ./scripts/build_deb.sh
    ./scripts/build_appimage.sh
    ;;
  Darwin)
    ./scripts/build_macos.sh
    ;;
  MINGW*|MSYS*|CYGWIN*)
    ./scripts/build_exe.sh
    ;;
  *)
    echo "[build_all] Unsupported OS for automated packaging: ${OS}"
    exit 1
    ;;
esac
