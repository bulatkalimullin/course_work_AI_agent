#!/usr/bin/env bash
set -euo pipefail

APP_NAME="coursework-agent"
APPDIR="build/AppDir"

echo "[build_appimage] Building Linux binary via PyInstaller..."
pyinstaller --clean --noconfirm packaging/pyinstaller.spec

rm -rf "${APPDIR}"
mkdir -p "${APPDIR}/usr/bin" "${APPDIR}/usr/share/applications"
cp "dist/${APP_NAME}" "${APPDIR}/usr/bin/${APP_NAME}"

cat > "${APPDIR}/${APP_NAME}.desktop" <<EOF
[Desktop Entry]
Type=Application
Name=Coursework Agent
Exec=${APP_NAME}
Icon=${APP_NAME}
Categories=Development;
EOF

echo "[build_appimage] To complete AppImage build install appimagetool and run:"
echo "  appimagetool ${APPDIR}"
