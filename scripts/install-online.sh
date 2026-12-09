#!/usr/bin/env bash
set -euo pipefail

REPO_URL="${SIHIZA_SUITE_REPO:-https://github.com/sihizatech-oss/sihiza-it-suite.git}"
INSTALL_HOME="${HOME}/.local/share/sihiza-suite/repo"

echo "==> Sihiza IT Suite — One-Line Linux Installer"

if command -v apt-get >/dev/null 2>&1; then
  MISSING=()
  for pkg in python3-gi gir1.2-gtk-3.0 git; do
    dpkg -s "${pkg}" >/dev/null 2>&1 || MISSING+=("${pkg}")
  done
  if [ ${#MISSING[@]} -gt 0 ]; then
    sudo apt-get update -qq
    sudo apt-get install -y "${MISSING[@]}"
  fi
fi

mkdir -p "$(dirname "${INSTALL_HOME}")"
if [ -d "${INSTALL_HOME}/.git" ]; then
  git -C "${INSTALL_HOME}" pull --ff-only
else
  rm -rf "${INSTALL_HOME}"
  git clone --depth 1 "${REPO_URL}" "${INSTALL_HOME}"
fi

cd "${INSTALL_HOME}"
bash ./install.sh
echo "Done! Run 'sihiza-suite' to open the Toolbox."
