"""Keyboard, gamepad and hot-plug handling."""

from __future__ import annotations

import pygame
from pygame._sdl2 import controller as sdl_controller

from .config import WINDOW_HEIGHT, WINDOW_WIDTH
from .game import InputSnapshot
from .linux_input import EvdevKeyboard
from .touch_input import FIELD_RECT, TouchGesture, contains

KEY_ACTIONS = {
    pygame.K_UP: ("p1_up", "menu_up"),
    pygame.K_RIGHT: ("p1_right",),
    pygame.K_DOWN: ("p1_down", "menu_down"),
    pygame.K_LEFT: ("p1_left",),
    pygame.K_SPACE: ("p1_fire", "confirm"),
    pygame.K_j: ("p1_fire", "confirm"),
    pygame.K_w: ("p2_up", "menu_up"),
    pygame.K_d: ("p2_right",),
    pygame.K_s: ("p2_down", "menu_down"),
    pygame.K_a: ("p2_left",),
    pygame.K_f: ("p2_fire", "confirm"),
    pygame.K_LSHIFT: ("p2_fire",),
    pygame.K_RSHIFT: ("p2_fire",),
    pygame.K_RETURN: ("confirm",),
    pygame.K_KP_ENTER: ("confirm",),
    pygame.K_p: ("pause",),
    pygame.K_ESCAPE: ("pause",),
    pygame.K_m: ("mute",),
    pygame.K_F10: ("quit",),
}

JOY_FIRE_BUTTONS = (
    pygame.CONTROLLER_BUTTON_A,
    pygame.CONTROLLER_BUTTON_B,
    pygame.CONTROLLER_BUTTON_X,
    pygame.CONTROLLER_BUTTON_Y,
    pygame.CONTROLLER_BUTTON_LEFTSHOULDER,
    pygame.CONTROLLER_BUTTON_RIGHTSHOULDER,
)
JOY_CONFIRM_BUTTONS = (pygame.CONTROLLER_BUTTON_A,)
JOY_PAUSE_BUTTONS = (pygame.CONTROLLER_BUTTON_START,)
JOY_BACK_BUTTON = pygame.CONTROLLER_BUTTON_BACK
JOY_DPAD_BUTTONS = {
    "left": pygame.CONTROLLER_BUTTON_DPAD_LEFT,
    "right": pygame.CONTROLLER_BUTTON_DPAD_RIGHT,
    "up": pygame.CONTROLLER_BUTTON_DPAD_UP,
    "down": pygame.CONTROLLER_BUTTON_DPAD_DOWN,
}
JOY_AXIS_THRESHOLD = 0.42
JOY_8BIT_CENTER = 128
JOY_8BIT_RANGE = 127
JOY_16BIT_RANGE = 32767


def _controller_attached(controller: sdl_controller.Controller) -> bool:
    attached = getattr(controller, "attached", True)
    try:
        return bool(attached() if callable(attached) else attached)
    except pygame.error:
        return False


def _controller_axis_mode(controller: sdl_controller.Controller) -> str:
    try:
        values = (
            controller.get_axis(pygame.CONTROLLER_AXIS_LEFTX),
            controller.get_axis(pygame.CONTROLLER_AXIS_LEFTY),
            controller.get_axis(pygame.CONTROLLER_AXIS_RIGHTX),
            controller.get_axis(pygame.CONTROLLER_AXIS_RIGHTY),
        )
    except pygame.error:
        return "normalized"
    if any(abs(value - JOY_8BIT_CENTER) <= 8 for value in values):
        return "unsigned8"
    return "normalized"


def _normalize_axis(value: float, mode: str) -> float:
    if mode == "unsigned8":
        normalized = (float(value) - JOY_8BIT_CENTER) / JOY_8BIT_RANGE
        return max(-1.0, min(1.0, normalized))
    if abs(value) <= 1.0:
        return float(value)
    return max(-1.0, min(1.0, float(value) / JOY_16BIT_RANGE))


def _raw_joystick_axes(
    controller: sdl_controller.Controller,
) -> tuple[float | None, float | None, tuple[int, int] | None]:
    try:
        joystick = controller.as_joystick()
    except (AttributeError, pygame.error):
        return None, None, None

    try:
        axes = joystick.get_numaxes()
        x_axis = joystick.get_axis(0) if axes >= 1 else None
        y_axis = joystick.get_axis(1) if axes >= 2 else None
        hat = joystick.get_hat(0) if joystick.get_numhats() else None
        return x_axis, y_axis, hat
    except pygame.error:
        return None, None, None


def _direction_from_axes(x_axis: float, y_axis: float) -> str | None:
    if max(abs(x_axis), abs(y_axis)) <= JOY_AXIS_THRESHOLD:
        return None
    if abs(x_axis) >= abs(y_axis):
        return "left" if x_axis < 0 else "right"
    return "up" if y_axis < 0 else "down"


def _add_gamepad_direction(actions: set[str], prefix: str, direction: str) -> None:
    actions.add(prefix + direction)
    if direction == "up":
        actions.add("menu_up")
    elif direction == "down":
        actions.add("menu_down")


class InputController:
    def __init__(self, use_evdev: bool = False) -> None:
        sdl_controller.init()
        self.controllers: list[sdl_controller.Controller] = []
        self.axis_modes: list[str] = []
        self.held_orders: dict[str, int] = {}
        self.next_order = 1
        self.quit_requested = False
        self._controller_count = -1
        self.touch = TouchGesture()
        self.tap_position: tuple[int, int] | None = None
        self._touch_source: str | None = None
        self._last_finger_ms = -1000
        self._refresh_controllers()
        self.keyboard = EvdevKeyboard() if use_evdev else None

    def _refresh_controllers(self) -> None:
        count = sdl_controller.get_count()
        attached = all(
            _controller_attached(controller) for controller in self.controllers
        )
        if count == self._controller_count and attached:
            return
        self._controller_count = count
        self.controllers = []
        self.axis_modes = []
        for index in range(count):
            try:
                controller = sdl_controller.Controller(index)
                controller.init()
            except pygame.error:
                continue
            if _controller_attached(controller):
                self.controllers.append(controller)
                self.axis_modes.append(_controller_axis_mode(controller))

    def _collect_keyboard(self) -> set[str]:
        actions: set[str] = set()
        keys = pygame.key.get_pressed()
        for key, mapped in KEY_ACTIONS.items():
            if keys[key]:
                actions.update(mapped)
        if self.keyboard is not None:
            actions.update(self.keyboard.poll())
        return actions

    def _collect_gamepad(
        self,
        controller: sdl_controller.Controller,
        player: int,
        axis_mode: str = "normalized",
    ) -> set[str]:
        prefix = f"p{player + 1}_"
        actions: set[str] = set()
        x_axis = _normalize_axis(
            controller.get_axis(pygame.CONTROLLER_AXIS_LEFTX), axis_mode
        )
        y_axis = _normalize_axis(
            controller.get_axis(pygame.CONTROLLER_AXIS_LEFTY), axis_mode
        )
        raw_x, raw_y, hat = _raw_joystick_axes(controller)
        if abs(x_axis) <= JOY_AXIS_THRESHOLD and raw_x is not None:
            x_axis = raw_x
        if abs(y_axis) <= JOY_AXIS_THRESHOLD and raw_y is not None:
            y_axis = raw_y
        dpad_x = int(controller.get_button(JOY_DPAD_BUTTONS["right"])) - int(
            controller.get_button(JOY_DPAD_BUTTONS["left"])
        )
        dpad_y = int(controller.get_button(JOY_DPAD_BUTTONS["down"])) - int(
            controller.get_button(JOY_DPAD_BUTTONS["up"])
        )
        if hat is not None:
            dpad_x += hat[0]
            dpad_y -= hat[1]
        direction = _direction_from_axes(dpad_x, dpad_y) or _direction_from_axes(
            x_axis, y_axis
        )
        if direction is not None:
            _add_gamepad_direction(actions, prefix, direction)
        for button in JOY_FIRE_BUTTONS:
            if controller.get_button(button):
                actions.add(prefix + "fire")
                if player == 0:
                    actions.add("confirm")
        for axis in (
            pygame.CONTROLLER_AXIS_TRIGGERLEFT,
            pygame.CONTROLLER_AXIS_TRIGGERRIGHT,
        ):
            if controller.get_axis(axis) > 0.5:
                actions.add(prefix + "fire")
                if player == 0:
                    actions.add("confirm")
        for button in JOY_CONFIRM_BUTTONS:
            if controller.get_button(button):
                actions.add("confirm")
        for button in JOY_PAUSE_BUTTONS:
            if controller.get_button(button):
                actions.add("pause")
        if controller.get_button(JOY_BACK_BUTTON):
            actions.add("back")
        return actions

    def _handle_touch_event(self, event: pygame.event.Event, now_ms: int) -> None:
        timestamp = now_ms / 1000.0
        if event.type == pygame.FINGERDOWN:
            self._last_finger_ms = now_ms
            if self.touch.active:
                return
            self._touch_source = "finger"
            self.touch.down(
                event.x * WINDOW_WIDTH,
                event.y * WINDOW_HEIGHT,
                timestamp,
            )
        elif event.type == pygame.FINGERMOTION:
            self._last_finger_ms = now_ms
            if self._touch_source == "finger":
                self.touch.move(
                    event.x * WINDOW_WIDTH,
                    event.y * WINDOW_HEIGHT,
                )
        elif event.type == pygame.FINGERUP:
            self._last_finger_ms = now_ms
            if self._touch_source == "finger":
                self.tap_position = self.touch.up(
                    event.x * WINDOW_WIDTH,
                    event.y * WINDOW_HEIGHT,
                    timestamp,
                )
                self._touch_source = None
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if now_ms - self._last_finger_ms < 120 or self.touch.active:
                return
            self._touch_source = "mouse"
            self.touch.down(event.pos[0], event.pos[1], timestamp)
        elif event.type == pygame.MOUSEMOTION:
            if self._touch_source == "mouse":
                self.touch.move(event.pos[0], event.pos[1])
        elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
            if self._touch_source == "mouse":
                self.tap_position = self.touch.up(
                    event.pos[0],
                    event.pos[1],
                    timestamp,
                )
                self._touch_source = None

    def snapshot(self) -> InputSnapshot:
        self.tap_position = None
        now_ms = pygame.time.get_ticks()
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.quit_requested = True
            elif event.type in (pygame.JOYDEVICEADDED, pygame.JOYDEVICEREMOVED):
                self._controller_count = -1
            self._handle_touch_event(event, now_ms)
        self._refresh_controllers()

        current: set[str] = self._collect_keyboard()
        for index, controller in enumerate(self.controllers):
            if index < 2:
                mode = self.axis_modes[index] if index < len(self.axis_modes) else "normalized"
                current.update(self._collect_gamepad(controller, index, mode))
        if self.touch.active and contains(FIELD_RECT, (round(self.touch.start_x), round(self.touch.start_y))):
            direction = self.touch.direction()
            if direction is not None:
                current.add("p1_" + direction)
        if "quit" in current:
            self.quit_requested = True

        pressed = {action for action in current if action not in self.held_orders}
        for action in current:
            if action not in self.held_orders:
                self.held_orders[action] = self.next_order
                self.next_order += 1
        for action in tuple(self.held_orders):
            if action not in current:
                del self.held_orders[action]
        return InputSnapshot(
            held=dict(self.held_orders),
            pressed=pressed,
            tap_position=self.tap_position,
        )
