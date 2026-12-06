#!/usr/bin/env bash
set -u

APP_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$APP_DIR"
wait_count=0

if [[ -z "${XDG_RUNTIME_DIR:-}" && -d "/run/user/$(id -u)" ]]; then
  export XDG_RUNTIME_DIR="/run/user/$(id -u)"
fi
if [[ -z "${WAYLAND_DISPLAY:-}" && -S "${XDG_RUNTIME_DIR:-}/wayland-0" ]]; then
  export WAYLAND_DISPLAY=wayland-0
fi
if command -v flock >/dev/null 2>&1; then
  exec 9>"${XDG_RUNTIME_DIR:-/tmp}/battle-city-local.lock"
  if ! flock -n 9; then
    echo "battle-city-local: already running" >&2
    exit 0
  fi
fi
if [[ -n "${WAYLAND_DISPLAY:-}" ]]; then
  export SDL_VIDEODRIVER=wayland
  while true; do
    /usr/bin/python3 -m battle_city.main --driver wayland "$@"
    status=$?
    (( status == 0 )) && exit 0
    sleep 2
  done
fi

if [[ -n "${BATTLE_CITY_LOCAL_DRIVER:-}" ]]; then
  export SDL_VIDEODRIVER="$BATTLE_CITY_LOCAL_DRIVER"
  exec /usr/bin/python3 -m battle_city.main "$@"
fi

while true; do
  for fb in /dev/fb*; do
    [[ -e "$fb" ]] || continue
    fb_name="/sys/class/graphics/$(basename "$fb")/name"
    if [[ -e "$fb_name" ]] && grep -qi "ili9486" "$fb_name"; then
      export SDL_VIDEODRIVER=dummy
      exec /usr/bin/python3 -m battle_city.main --framebuffer "$fb" "$@"
    fi
  done
  if [[ -e /dev/fb1 ]]; then
    export SDL_VIDEODRIVER=fbcon
    export SDL_FBDEV=/dev/fb1
    break
  fi
  for status_path in /sys/class/drm/card*-*/status; do
    [[ -e "$status_path" ]] || continue
    if [[ "$(cat "$status_path" 2>/dev/null)" == "connected" ]]; then
      connector="$(basename "$(dirname "$status_path")")"
      card="${connector%%-*}"
      if [[ -e "/dev/dri/$card" ]]; then
        export SDL_VIDEODRIVER=kmsdrm
        export SDL_VIDEO_KMSDRM_DEVICE="/dev/dri/$card"
        exec /usr/bin/python3 -m battle_city.main "$@"
      fi
    fi
  done
  if [[ -e /dev/fb0 ]]; then
    export SDL_VIDEODRIVER=fbcon
    export SDL_FBDEV=/dev/fb0
    break
  fi
  if (( wait_count % 15 == 0 )); then
    echo "battle-city-local: waiting for 480x320 display" >&2
  fi
  ((wait_count += 1))
  sleep 2
done

exec /usr/bin/python3 -m battle_city.main "$@"
