#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
APP_DIR="$(cd "$SCRIPT_DIR/.." && pwd)"
MONOREPO_DIR="$(cd "$APP_DIR/../.." && pwd)"
TARGET_ROOT="${TARGET_ROOT:-/home/bob/raspberrypi}"
TARGET_DIR="$TARGET_ROOT/apps/desktop-gamepad"
TARGET_HOME="${TARGET_HOME:-/home/bob}"
TOOLS_DIR="$TARGET_HOME/.local/lib/desktop-gamepad/bin"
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

install -d "$TOOLS_DIR" "$AUTOSTART_DIR" "$APPLICATIONS_DIR"

install_tool() {
  local name="$1"
  local package="$2"
  if command -v "$name" >/dev/null 2>&1 || [[ -x "$TOOLS_DIR/$name" ]]; then
    return
  fi

  local temporary
  temporary="$(mktemp -d)"
  if ! (cd "$temporary" && apt-get download "$package" >/dev/null 2>&1); then
    rm -rf "$temporary"
    echo "Unable to download $package; install it manually and retry." >&2
    return 1
  fi
  dpkg-deb -x "$temporary"/*.deb "$temporary/root"
  install -m 0755 "$temporary/root/usr/bin/$name" "$TOOLS_DIR/$name"
  rm -rf "$temporary"
}

install_tool wlrctl wlrctl
install_tool wtype wtype
chmod +x "$TARGET_DIR/deploy/start_desktop_gamepad.sh"

for destination in \
  "$APPLICATIONS_DIR/desktop-gamepad.desktop" \
  "$AUTOSTART_DIR/desktop-gamepad.desktop"; do
  source_file="$TARGET_DIR/deploy/desktop-gamepad.desktop"
  if [[ "$destination" == "$AUTOSTART_DIR/desktop-gamepad.desktop" ]]; then
    source_file="$TARGET_DIR/deploy/desktop-gamepad-autostart.desktop"
  fi
  sed "s#^Exec=.*#Exec=$TARGET_DIR/deploy/start_desktop_gamepad.sh#" \
    "$source_file" > "$destination"
  chmod 0644 "$destination"
done

if command -v update-desktop-database >/dev/null 2>&1; then
  update-desktop-database "$APPLICATIONS_DIR" 2>/dev/null || true
fi

echo "Installed the desktop gamepad mapper."
echo "It will start automatically with the next Labwc login."
echo "Log: ${TARGET_HOME}/.local/state/desktop-gamepad/desktop-gamepad.log"
