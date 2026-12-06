#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
APP_DIR="$(cd "$SCRIPT_DIR/.." && pwd)"
MONOREPO_DIR="$(cd "$APP_DIR/../.." && pwd)"
TARGET_ROOT="${TARGET_ROOT:-/home/bob/raspberrypi}"
TARGET_DIR="$TARGET_ROOT/apps/battle-city-local"
SERVICE_NAME="battle-city-local"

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
sudo install -m 0644 "$TARGET_DIR/deploy/$SERVICE_NAME.service" "/etc/systemd/system/$SERVICE_NAME.service"
sudo systemctl daemon-reload
sudo systemctl enable --now "$SERVICE_NAME"
sudo systemctl --no-pager --full status "$SERVICE_NAME"
