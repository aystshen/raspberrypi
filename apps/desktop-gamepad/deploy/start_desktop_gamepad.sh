#!/usr/bin/env bash
set -u

APP_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
TOOLS_DIR="${HOME}/.local/lib/desktop-gamepad/bin"
STATE_DIR="${XDG_STATE_HOME:-${HOME}/.local/state}/desktop-gamepad"

if [[ -z "${XDG_RUNTIME_DIR:-}" && -d "/run/user/$(id -u)" ]]; then
  export XDG_RUNTIME_DIR="/run/user/$(id -u)"
fi
if [[ -z "${WAYLAND_DISPLAY:-}" && -S "${XDG_RUNTIME_DIR:-}/wayland-0" ]]; then
  export WAYLAND_DISPLAY=wayland-0
fi

mkdir -p "$STATE_DIR"
export PATH="$TOOLS_DIR:$PATH"
export PYGAME_HIDE_SUPPORT_PROMPT=1
export SDL_VIDEODRIVER=dummy
export SDL_AUDIODRIVER=dummy

exec /usr/bin/python3 "$APP_DIR/desktop_gamepad.py" \
  >>"$STATE_DIR/desktop-gamepad.log" 2>&1
