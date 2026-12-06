"""Keyboard, gamepad and hot-plug handling."""

from __future__ import annotations

import pygame
from pygame._sdl2 import controller as sdl_controller

from .game import InputSnapshot
from .linux_input import EvdevKeyboard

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
JOY_PAUSE_BUTTONS = (
    pygame.CONTROLLER_BUTTON_START,
    pygame.CONTROLLER_BUTTON_BACK,
)
JOY_DPAD_BUTTONS = {
    "left": pygame.CONTROLLER_BUTTON_DPAD_LEFT,
    "right": pygame.CONTROLLER_BUTTON_DPAD_RIGHT,
    "up": pygame.CONTROLLER_BUTTON_DPAD_UP,
    "down": pygame.CONTROLLER_BUTTON_DPAD_DOWN,
}


class InputController:
    def __init__(self) -> None:
        sdl_controller.init()
        self.controllers: list[sdl_controller.Controller] = []
        self.held_orders: dict[str, int] = {}
        self.next_order = 1
        self.quit_requested = False
        self._controller_count = -1
        self._refresh_controllers()
        self.keyboard = EvdevKeyboard()

    def _refresh_controllers(self) -> None:
        count = sdl_controller.get_count()
        attached = all(controller.attached for controller in self.controllers)
        if count == self._controller_count and attached:
            return
        self._controller_count = count
        self.controllers = []
        for index in range(count):
            try:
                controller = sdl_controller.Controller(index)
                controller.init()
            except pygame.error:
                continue
            if controller.attached:
                self.controllers.append(controller)

    def _collect_keyboard(self) -> set[str]:
        actions: set[str] = set()
        keys = pygame.key.get_pressed()
        for key, mapped in KEY_ACTIONS.items():
            if keys[key]:
                actions.update(mapped)
        actions.update(self.keyboard.poll())
        return actions

    def _collect_gamepad(self, controller: sdl_controller.Controller, player: int) -> set[str]:
        prefix = f"p{player + 1}_"
        actions: set[str] = set()
        x_axis = controller.get_axis(pygame.CONTROLLER_AXIS_LEFTX)
        y_axis = controller.get_axis(pygame.CONTROLLER_AXIS_LEFTY)
        if x_axis < -0.42:
            actions.add(prefix + "left")
        elif x_axis > 0.42:
            actions.add(prefix + "right")
        if y_axis < -0.42:
            actions.add(prefix + "up")
            actions.add("menu_up")
        elif y_axis > 0.42:
            actions.add(prefix + "down")
            actions.add("menu_down")
        for direction, button in JOY_DPAD_BUTTONS.items():
            if controller.get_button(button):
                actions.add(prefix + direction)
                if direction == "up":
                    actions.add("menu_up")
                elif direction == "down":
                    actions.add("menu_down")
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
        return actions

    def snapshot(self) -> InputSnapshot:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.quit_requested = True
            elif event.type in (pygame.JOYDEVICEADDED, pygame.JOYDEVICEREMOVED):
                self._controller_count = -1
        self._refresh_controllers()

        current: set[str] = self._collect_keyboard()
        for index, controller in enumerate(self.controllers):
            if index < 2:
                current.update(self._collect_gamepad(controller, index))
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
        return InputSnapshot(held=dict(self.held_orders), pressed=pressed)
