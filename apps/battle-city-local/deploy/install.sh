#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
APP_DIR="$(cd "$SCRIPT_DIR/.." && pwd)"
MONOREPO_DIR="$(cd "$APP_DIR/../.." && pwd)"
TARGET_ROOT="${TARGET_ROOT:-/home/bob/raspberrypi}"
TARGET_DIR="$TARGET_ROOT/apps/battle-city-local"
TARGET_HOME="${TARGET_HOME:-/home/bob}"
AUTOSTART_DIR="$TARGET_HOME/.config/autostart"
APPLICATIONS_DIR="$TARGET_HOME/.local/share/applications"

if [[ "$MONOREPO_DIR" != "$TARGET_ROOT" ]]; then
  mkdir -p "$TARGET_ROOT/apps"
  rsync -a --delete \
    --exclude '.git' \
    --exclude '.agents' \
    --exclude 'node_modules' \
    --exclude '__pycache__' \
    --exclude '.DS_Store' \
    "$MONOREPO_DIR"/ "$TARGET_ROOT"/
fi

missing_packages=0
if ! python3 -c "import pygame" >/dev/null 2>&1; then
  missing_packages=1
fi
for package in libegl1 libegl-mesa0 libgles2 libgl1-mesa-dri; do
  if ! dpkg-query -W -f='${Status}' "$package" 2>/dev/null | grep -q "install ok installed"; then
    missing_packages=1
  fi
done

if (( missing_packages )); then
  sudo apt-get update
  sudo apt-get install -y \
    python3-pygame \
    libegl1 \
    libegl-mesa0 \
    libgles2 \
    libgl1-mesa-dri
fi

chmod +x "$TARGET_DIR/deploy/start_local.sh"

if [[ -f "/etc/systemd/system/battle-city-local.service" ]]; then
  sudo systemctl disable --now battle-city-local.service 2>/dev/null || true
  sudo rm -f /etc/systemd/system/battle-city-local.service
  sudo systemctl daemon-reload
fi

install -d "$AUTOSTART_DIR" "$APPLICATIONS_DIR"
for destination in \
  "$AUTOSTART_DIR/battle-city-local.desktop" \
  "$APPLICATIONS_DIR/battle-city-local.desktop"; do
  sed "s#^Exec=.*#Exec=$TARGET_DIR/deploy/start_local.sh#" \
    "$TARGET_DIR/deploy/battle-city-local.desktop" > "$destination"
  chmod 0644 "$destination"
done

echo "Installed Battle City desktop autostart."
echo "Launch it from the desktop application menu, or log out and back in."
