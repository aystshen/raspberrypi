"""Map a gamepad to the Labwc desktop without root or uinput access."""

from __future__ import annotations

import argparse
import fcntl
import math
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

MOVE_SPEED = 360.0
DEADZONE = 0.18
MOVE_INTERVAL = 1.0 / 30.0
SCROLL_REPEAT = 0.14
GAME_CHECK_INTERVAL = 0.5
GAME_MARKER = b"battle_city.main"

BUTTON_ACTIONS: dict[str, tuple[str, ...]] = {
    "a": ("click", "left"),
    "b": ("click", "right"),
    "x": ("key", "Return"),
    "y": ("key", "Escape"),
    "back": ("key", "Escape"),
    "start": ("key", "Super_L"),
    "leftshoulder": ("scroll", "-3", "0"),
    "rightshoulder": ("scroll", "3", "0"),
}


def normalize_axis(value: float, mode: str) -> float:
    if mode == "unsigned8":
        if abs(value - 128) <= 8:
            return 0.0
        if abs(value) <= 255:
            normalized = (float(value) - 128.0) / 127.0
        elif value > 0:
            normalized = (float(value) - 128.0) / (32767.0 - 128.0)
        else:
            normalized = (float(value) - 128.0) / (32768.0 + 128.0)
        return max(-1.0, min(1.0, normalized))
    if abs(value) <= 1.0:
        return float(value)
    return max(-1.0, min(1.0, float(value) / 32767.0))


def detect_axis_mode(values: tuple[float, ...]) -> str:
    if any(abs(value - 128) <= 8 for value in values):
        return "unsigned8"
    return "normalized"


def deadzone_vector(x_axis: float, y_axis: float) -> tuple[float, float]:
    magnitude = math.hypot(x_axis, y_axis)
    if magnitude <= DEADZONE:
        return 0.0, 0.0
    scale = min(1.0, (magnitude - DEADZONE) / (1.0 - DEADZONE))
    return x_axis / magnitude * scale, y_axis / magnitude * scale


def movement_vector(
    x_axis: float,
    y_axis: float,
    dpad_x: int,
    dpad_y: int,
) -> tuple[float, float]:
    if dpad_x or dpad_y:
        magnitude = math.hypot(dpad_x, dpad_y)
        return dpad_x / magnitude, dpad_y / magnitude
    return deadzone_vector(x_axis, y_axis)


def button_action(name: str) -> tuple[str, ...] | None:
    return BUTTON_ACTIONS.get(name)


def controller_attached(controller: object | None) -> bool:
    if controller is None:
        return False
    attached = getattr(controller, "attached", True)
    try:
        return bool(attached() if callable(attached) else attached)
    except Exception:
        return False


def game_is_running(proc_root: Path = Path("/proc")) -> bool:
    try:
        processes = list(proc_root.iterdir())
    except OSError:
        return False
    for process in processes:
        if not process.name.isdigit():
            continue
        try:
            command = (process / "cmdline").read_bytes()
        except OSError:
            continue
        if GAME_MARKER in command:
            return True
    return False


def acquire_lock() -> object | None:
    runtime = Path(os.environ.get("XDG_RUNTIME_DIR", "/tmp"))
    handle = (runtime / "desktop-gamepad.lock").open("w")
    try:
        fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        handle.close()
        return None
    return handle


class WaylandInjector:
    def __init__(self, wlrctl: str, wtype: str, dry_run: bool = False) -> None:
        self.wlrctl = wlrctl
        self.wtype = wtype
        self.dry_run = dry_run

    def _run(self, command: list[str]) -> None:
        if self.dry_run:
            print("inject:", " ".join(command), flush=True)
            return
        try:
            subprocess.run(
                command,
                check=False,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                timeout=1.0,
            )
        except (OSError, subprocess.TimeoutExpired) as exc:
            print(f"inject failed: {exc}", file=sys.stderr, flush=True)

    def move(self, dx: int, dy: int) -> None:
        if dx or dy:
            self._run([self.wlrctl, "pointer", "move", str(dx), str(dy)])

    def click(self, button: str) -> None:
        self._run([self.wlrctl, "pointer", "click", button])

    def scroll(self, dy: str, dx: str) -> None:
        self._run([self.wlrctl, "pointer", "scroll", dy, dx])

    def key(self, name: str) -> None:
        self._run([self.wtype, "-k", name])


class ControllerReader:
    def __init__(self) -> None:
        import pygame
        from pygame._sdl2 import controller as sdl_controller

        self.pygame = pygame
        self.sdl_controller = sdl_controller
        pygame.init()
        sdl_controller.init()
        self.controller = None
        self.count = -1
        self.axis_mode = "normalized"
        self.buttons = {
            "a": pygame.CONTROLLER_BUTTON_A,
            "b": pygame.CONTROLLER_BUTTON_B,
            "x": pygame.CONTROLLER_BUTTON_X,
            "y": pygame.CONTROLLER_BUTTON_Y,
            "back": pygame.CONTROLLER_BUTTON_BACK,
            "start": pygame.CONTROLLER_BUTTON_START,
            "leftshoulder": pygame.CONTROLLER_BUTTON_LEFTSHOULDER,
            "rightshoulder": pygame.CONTROLLER_BUTTON_RIGHTSHOULDER,
            "dpad_up": pygame.CONTROLLER_BUTTON_DPAD_UP,
            "dpad_down": pygame.CONTROLLER_BUTTON_DPAD_DOWN,
            "dpad_left": pygame.CONTROLLER_BUTTON_DPAD_LEFT,
            "dpad_right": pygame.CONTROLLER_BUTTON_DPAD_RIGHT,
        }
        self.refresh()

    def refresh(self) -> None:
        count = self.sdl_controller.get_count()
        attached = controller_attached(self.controller)
        if count == self.count and attached:
            return
        self.count = count
        self.controller = None
        if count == 0:
            return
        try:
            controller = self.sdl_controller.Controller(0)
            controller.init()
        except self.pygame.error:
            return
        if not controller_attached(controller):
            return
        self.controller = controller
        axes = (
            controller.get_axis(self.pygame.CONTROLLER_AXIS_LEFTX),
            controller.get_axis(self.pygame.CONTROLLER_AXIS_LEFTY),
            controller.get_axis(self.pygame.CONTROLLER_AXIS_RIGHTX),
            controller.get_axis(self.pygame.CONTROLLER_AXIS_RIGHTY),
        )
        self.axis_mode = detect_axis_mode(axes)
        print(
            f"connected: {controller.name}, axis mode={self.axis_mode}",
            flush=True,
        )

    def read(self) -> tuple[float, float, int, int, set[str]] | None:
        self.pygame.event.pump()
        self.refresh()
        controller = self.controller
        if controller is None:
            return None
        try:
            x_axis = normalize_axis(
                controller.get_axis(self.pygame.CONTROLLER_AXIS_LEFTX),
                self.axis_mode,
            )
            y_axis = normalize_axis(
                controller.get_axis(self.pygame.CONTROLLER_AXIS_LEFTY),
                self.axis_mode,
            )
            pressed = {
                name
                for name, button in self.buttons.items()
                if controller.get_button(button)
            }
        except self.pygame.error:
            self.controller = None
            self.count = -1
            return None
        dpad_x = int("dpad_right" in pressed) - int("dpad_left" in pressed)
        dpad_y = int("dpad_down" in pressed) - int("dpad_up" in pressed)
        return x_axis, y_axis, dpad_x, dpad_y, pressed


def apply_action(injector: WaylandInjector, action: tuple[str, ...]) -> None:
    kind = action[0]
    if kind == "click":
        injector.click(action[1])
    elif kind == "key":
        injector.key(action[1])
    elif kind == "scroll":
        injector.scroll(action[1], action[2])


def run(args: argparse.Namespace) -> int:
    lock = acquire_lock()
    if lock is None:
        print("desktop-gamepad is already running", flush=True)
        return 0

    wlrctl = shutil.which("wlrctl")
    wtype = shutil.which("wtype")
    if not args.dry_run and (wlrctl is None or wtype is None):
        print(
            "desktop-gamepad: wlrctl and wtype are required",
            file=sys.stderr,
            flush=True,
        )
        return 2
    injector = WaylandInjector(wlrctl or "wlrctl", wtype or "wtype", args.dry_run)
    reader = ControllerReader()

    print(
        "desktop-gamepad started; Battle City pauses desktop mapping",
        flush=True,
    )
    previous_buttons: set[str] = set()
    accumulator_x = 0.0
    accumulator_y = 0.0
    last_move = time.monotonic()
    last_scroll: dict[str, float] = {}
    next_game_check = 0.0
    game_active = False
    resume_guard = False

    try:
        while True:
            now = time.monotonic()
            if not args.allow_during_game and now >= next_game_check:
                next_game_check = now + GAME_CHECK_INTERVAL
                running = game_is_running()
                if running:
                    if not game_active:
                        print("Battle City running; desktop mapping paused", flush=True)
                    game_active = True
                    resume_guard = True
                    previous_buttons.clear()
                    accumulator_x = 0.0
                    accumulator_y = 0.0
                    last_move = now
                    time.sleep(0.05)
                    continue
                if game_active:
                    print("Battle City stopped; desktop mapping resumed", flush=True)
                    game_active = False

            state = reader.read()
            if state is None:
                time.sleep(0.05)
                continue
            x_axis, y_axis, dpad_x, dpad_y, pressed = state
            if resume_guard:
                previous_buttons = set(pressed)
                last_move = now
                resume_guard = False
                time.sleep(0.01)
                continue

            for name in pressed - previous_buttons:
                action = button_action(name)
                if action is None:
                    continue
                apply_action(injector, action)
                if action[0] == "scroll":
                    last_scroll[name] = now
            for name in ("leftshoulder", "rightshoulder"):
                action = button_action(name)
                if (
                    action is not None
                    and name in pressed
                    and now - last_scroll.get(name, 0.0) >= SCROLL_REPEAT
                ):
                    apply_action(injector, action)
                    last_scroll[name] = now
            for name in tuple(last_scroll):
                if name not in pressed:
                    del last_scroll[name]
            previous_buttons = set(pressed)

            move_x, move_y = movement_vector(x_axis, y_axis, dpad_x, dpad_y)
            elapsed = min(0.1, now - last_move)
            if now - last_move >= MOVE_INTERVAL:
                if move_x or move_y:
                    accumulator_x += move_x * MOVE_SPEED * elapsed
                    accumulator_y += move_y * MOVE_SPEED * elapsed
                else:
                    accumulator_x = 0.0
                    accumulator_y = 0.0
                dx = int(accumulator_x)
                dy = int(accumulator_y)
                if dx or dy:
                    injector.move(dx, dy)
                    accumulator_x -= dx
                    accumulator_y -= dy
                last_move = now

            time.sleep(0.01)
    except KeyboardInterrupt:
        pass
    finally:
        lock.close()
        print("desktop-gamepad stopped", flush=True)
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Map a gamepad to the Raspberry Pi Labwc desktop"
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="print injected actions instead of sending them",
    )
    parser.add_argument(
        "--allow-during-game",
        action="store_true",
        help="keep desktop mapping active while Battle City runs",
    )
    return run(parser.parse_args(argv))


if __name__ == "__main__":
    raise SystemExit(main())
