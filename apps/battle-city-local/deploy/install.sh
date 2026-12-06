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
DESKTOP_DIR="$TARGET_HOME/Desktop"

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

install -d "$APPLICATIONS_DIR" "$DESKTOP_DIR"
for destination in \
  "$APPLICATIONS_DIR/battle-city-local.desktop" \
  "$DESKTOP_DIR/battle-city-local.desktop"; do
  sed "s#^Exec=.*#Exec=$TARGET_DIR/deploy/start_local.sh#" \
    "$TARGET_DIR/deploy/battle-city-local.desktop" > "$destination"
done
chmod 0644 "$APPLICATIONS_DIR/battle-city-local.desktop"
chmod 0755 "$DESKTOP_DIR/battle-city-local.desktop"
rm -f "$AUTOSTART_DIR/battle-city-local.desktop"
if command -v gio >/dev/null 2>&1; then
  gio set "$DESKTOP_DIR/battle-city-local.desktop" metadata::trusted true 2>/dev/null || true
fi
if command -v update-desktop-database >/dev/null 2>&1; then
  update-desktop-database "$APPLICATIONS_DIR" 2>/dev/null || true
fi
python3 "$TARGET_DIR/deploy/configure_labwc_touch.py" \
  "$TARGET_HOME/.config/labwc/rc.xml"
PCMANFM_CONFIG="$TARGET_HOME/.config/pcmanfm/default/pcmanfm.conf"
if [[ -f "$PCMANFM_CONFIG" ]]; then
  if grep -q '^single_click=' "$PCMANFM_CONFIG"; then
    sed -i 's/^single_click=.*/single_click=1/' "$PCMANFM_CONFIG"
  else
    sed -i '/^\[config\]/a single_click=1' "$PCMANFM_CONFIG"
  fi
  if grep -q '^quick_exec=' "$PCMANFM_CONFIG"; then
    sed -i 's/^quick_exec=.*/quick_exec=1/' "$PCMANFM_CONFIG"
  else
    sed -i '/^\[config\]/a quick_exec=1' "$PCMANFM_CONFIG"
  fi
fi
if command -v pgrep >/dev/null 2>&1 && pgrep -x labwc >/dev/null 2>&1; then
  pkill -HUP -x labwc 2>/dev/null || true
fi
if command -v pgrep >/dev/null 2>&1 && pgrep -x pcmanfm >/dev/null 2>&1; then
  env DBUS_SESSION_BUS_ADDRESS="unix:path=${XDG_RUNTIME_DIR:-/run/user/$(id -u)}/bus" \
    pcmanfm --reconfigure 2>/dev/null || true
fi

echo "Installed the Battle City application-menu and desktop shortcuts."
echo "Autostart is disabled."
echo "Configured the ADS7846 touchscreen for the Labwc desktop."
echo "Enabled single-click, no-prompt launching for the touchscreen desktop."
