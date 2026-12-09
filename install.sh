#!/usr/bin/env bash
set -euo pipefail

REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BIN_DIR="${HOME}/.local/bin"
ICON_DIR="${HOME}/.local/share/icons/hicolor/scalable/apps"
APP_DIR="${HOME}/.local/share/applications"

APP_HOME="${HOME}/.local/share/sihiza-suite/app"
mkdir -p "${BIN_DIR}" "${ICON_DIR}" "${APP_DIR}" "${APP_HOME}"
rm -rf "${APP_HOME}/src" "${APP_HOME}/assets"
cp -r "${REPO_DIR}/src" "${REPO_DIR}/assets" "${APP_HOME}/"
find "${APP_HOME}/src" -name "__pycache__" -type d -exec rm -rf {} +

cat > "${BIN_DIR}/sihiza-suite" <<EOF
#!/usr/bin/env bash
export PYTHONPATH="${APP_HOME}/src\${PYTHONPATH:+:\$PYTHONPATH}"
exec python3 -m sihiza_suite "\$@"
EOF
chmod +x "${BIN_DIR}/sihiza-suite"

cp "${REPO_DIR}/assets/sihiza-suite.svg" "${ICON_DIR}/sihiza-suite.svg"

cat > "${APP_DIR}/sihiza-suite.desktop" <<EOF
[Desktop Entry]
Type=Application
Name=Sihiza IT Suite
Comment=Lightweight Linux IT Toolbox & Launcher
Exec=${BIN_DIR}/sihiza-suite
Icon=sihiza-suite
Terminal=false
Categories=System;Utility;
StartupNotify=true
EOF

echo "Installed! Run 'sihiza-suite' to launch."
