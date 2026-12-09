#!/usr/bin/env bash
set -euo pipefail

REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BIN_DIR="${HOME}/.local/bin"
ICON_DIR="${HOME}/.local/share/icons/hicolor/scalable/apps"
APP_DIR="${HOME}/.local/share/applications"

mkdir -p "${BIN_DIR}" "${ICON_DIR}" "${APP_DIR}"

cat > "${BIN_DIR}/sihiza-suite" <<EOF
#!/usr/bin/env bash
export PYTHONPATH="${REPO_DIR}/src\${PYTHONPATH:+:\$PYTHONPATH}"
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
