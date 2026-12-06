"""Minimal Linux evdev keyboard reader for headless framebuffer mode."""

from __future__ import annotations

import os
import re
import struct
import time
from pathlib import Path

EV_KEY = 1

LINUX_KEY_ACTIONS = {
    1: ("pause",),  # KEY_ESC
    17: ("p2_up", "menu_up"),  # KEY_W
    25: ("pause",),  # KEY_P
    28: ("confirm",),  # KEY_ENTER
    30: ("p2_left",),  # KEY_A
    31: ("p2_down", "menu_down"),  # KEY_S
    32: ("p2_right",),  # KEY_D
    33: ("p2_fire", "confirm"),  # KEY_F
    36: ("p1_fire", "confirm"),  # KEY_J
    42: ("p2_fire",),  # KEY_LEFTSHIFT
    50: ("mute",),  # KEY_M
    54: ("p2_fire",),  # KEY_RSHIFT
    57: ("p1_fire", "confirm"),  # KEY_SPACE
    68: ("quit",),  # KEY_F10
    96: ("confirm",),  # KEY_KPENTER
    103: ("p1_up", "menu_up"),  # KEY_UP
    105: ("p1_left",),  # KEY_LEFT
    106: ("p1_right",),  # KEY_RIGHT
    108: ("p1_down", "menu_down"),  # KEY_DOWN
}

EXCLUDED_DEVICE_NAMES = (
    "pwr_button",
    "vc4-hdmi",
    "ads7846",
)


class EvdevKeyboard:
    _EVENT = struct.Struct("llHHi")

    def __init__(self) -> None:
        self._devices: dict[int, set[int]] = {}
        self._paths: dict[int, str] = {}
        self._last_scan = 0.0
        if Path("/proc/bus/input/devices").exists():
            self._scan()

    def _scan(self) -> None:
        self._last_scan = time.monotonic()
        try:
            text = Path("/proc/bus/input/devices").read_text()
        except OSError:
            return
        for block in text.split("\n\n"):
            name_match = re.search(r"^N: Name=\"(.+)\"$", block, re.MULTILINE)
            handler_match = re.search(r"^H: Handlers=(.+)$", block, re.MULTILINE)
            if not name_match or not handler_match:
                continue
            name = name_match.group(1).lower()
            if any(excluded in name for excluded in EXCLUDED_DEVICE_NAMES):
                continue
            handlers = handler_match.group(1).split()
            if "kbd" not in handlers:
                continue
            event_name = next(
                (handler for handler in handlers if handler.startswith("event")),
                None,
            )
            if event_name is None:
                continue
            path = f"/dev/input/{event_name}"
            if path in self._paths.values():
                continue
            try:
                fd = os.open(path, os.O_RDONLY | os.O_NONBLOCK | os.O_CLOEXEC)
            except OSError:
                continue
            self._devices[fd] = set()
            self._paths[fd] = path

    def _drop(self, fd: int) -> None:
        try:
            os.close(fd)
        except OSError:
            pass
        self._devices.pop(fd, None)
        self._paths.pop(fd, None)

    def poll(self) -> set[str]:
        now = time.monotonic()
        if now - self._last_scan >= 1.0:
            self._scan()
        for fd in tuple(self._devices):
            while True:
                try:
                    chunk = os.read(fd, self._EVENT.size * 64)
                except BlockingIOError:
                    break
                except OSError:
                    self._drop(fd)
                    break
                if not chunk:
                    break
                for offset in range(0, len(chunk) - self._EVENT.size + 1, self._EVENT.size):
                    _, _, event_type, code, value = self._EVENT.unpack_from(chunk, offset)
                    if event_type != EV_KEY:
                        continue
                    if value == 1:
                        self._devices[fd].add(code)
                    elif value == 0:
                        self._devices[fd].discard(code)
        held = set().union(*self._devices.values()) if self._devices else set()
        actions: set[str] = set()
        for code in held:
            actions.update(LINUX_KEY_ACTIONS.get(code, ()))
        return actions

