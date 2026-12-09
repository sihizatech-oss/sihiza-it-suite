#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
VERSION="1.0.0"
PKG_NAME="sihiza-it-suite"
BUILD_ROOT="${ROOT_DIR}/dist/${PKG_NAME}_${VERSION}_all"

rm -rf "${BUILD_ROOT}"
mkdir -p \
  "${BUILD_ROOT}/DEBIAN" \
  "${BUILD_ROOT}/usr/bin" \
  "${BUILD_ROOT}/usr/lib/sihiza-suite" \
  "${BUILD_ROOT}/usr/share/applications" \
  "${BUILD_ROOT}/usr/share/icons/hicolor/scalable/apps"

cp -r "${ROOT_DIR}/src" "${BUILD_ROOT}/usr/lib/sihiza-suite/"
find "${BUILD_ROOT}/usr/lib/sihiza-suite/src" -name "__pycache__" -type d -exec rm -rf {} +
cp -r "${ROOT_DIR}/assets" "${BUILD_ROOT}/usr/lib/sihiza-suite/"
cp "${ROOT_DIR}/assets/sihiza-suite.svg" "${BUILD_ROOT}/usr/share/icons/hicolor/scalable/apps/sihiza-suite.svg"

cat > "${BUILD_ROOT}/usr/bin/sihiza-suite" <<'EOF'
#!/usr/bin/env bash
export PYTHONPATH="/usr/lib/sihiza-suite/src${PYTHONPATH:+:$PYTHONPATH}"
exec python3 -m sihiza_suite "$@"
EOF
chmod 0755 "${BUILD_ROOT}/usr/bin/sihiza-suite"

cat > "${BUILD_ROOT}/usr/share/applications/sihiza-suite.desktop" <<'EOF'
[Desktop Entry]
Type=Application
Name=Sihiza IT Suite
Comment=Lightweight Linux IT Toolbox & Launcher
Exec=/usr/bin/sihiza-suite
Icon=sihiza-suite
Terminal=false
Categories=System;Utility;
StartupNotify=true
EOF

cat > "${BUILD_ROOT}/DEBIAN/control" <<EOF
Package: ${PKG_NAME}
Version: ${VERSION}
Section: utils
Priority: optional
Architecture: all
Maintainer: Sihiza Tech <sihizatech@gmail.com>
Depends: python3 (>= 3.10), python3-gi, gir1.2-gtk-3.0, git
Homepage: https://github.com/sihizatech-oss/sihiza-it-suite
Description: Lightweight Linux IT Toolbox & Launcher
 OS-aware launcher and background installer for Sihiza open-source Linux tools
 including Sihiza HUD, PortGuard, DockLens, DiskPulse, and QuickSSH.
EOF

OUT_DEB="${ROOT_DIR}/dist/${PKG_NAME}_${VERSION}_all.deb"
dpkg-deb --build --root-owner-group "${BUILD_ROOT}" "${OUT_DEB}"
rm -rf "${BUILD_ROOT}"
echo "Built: ${OUT_DEB}"
