"""Keyboard, gamepad and hot-plug handling."""

from __future__ import annotations

import pygame

from .game import InputSnapshot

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

JOY_FIRE_BUTTONS = {0, 1, 2, 3, 5}
JOY_CONFIRM_BUTTONS = {0, 9}
JOY_PAUSE_BUTTONS = {6, 7, 9}


class InputController:
    def __init__(self) -> None:
        pygame.joystick.init()
        self.joysticks: list[pygame.joystick.Joystick] = []
        self.held_orders: dict[str, int] = {}
        self.next_order = 1
        self.quit_requested = False
        self._joystick_count = -1
        self._refresh_joysticks()

    def _refresh_joysticks(self) -> None:
        count = pygame.joystick.get_count()
        if count == self._joystick_count:
            return
        self._joystick_count = count
        self.joysticks = []
        for index in range(count):
            joystick = pygame.joystick.Joystick(index)
            joystick.init()
            self.joysticks.append(joystick)

    def _collect_keyboard(self) -> set[str]:
        actions: set[str] = set()
        keys = pygame.key.get_pressed()
        for key, mapped in KEY_ACTIONS.items():
            if keys[key]:
                actions.update(mapped)
        return actions

    def _collect_joystick(self, joystick: pygame.joystick.Joystick, player: int) -> set[str]:
        prefix = f"p{player + 1}_"
        actions: set[str] = set()
        axes = joystick.get_numaxes()
        if axes >= 2:
            x_axis = joystick.get_axis(0)
            y_axis = joystick.get_axis(1)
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
        if joystick.get_numhats() > 0:
            hat_x, hat_y = joystick.get_hat(0)
            if hat_x < 0:
                actions.add(prefix + "left")
            elif hat_x > 0:
                actions.add(prefix + "right")
            if hat_y > 0:
                actions.add(prefix + "up")
                actions.add("menu_up")
            elif hat_y < 0:
                actions.add(prefix + "down")
                actions.add("menu_down")
        buttons = joystick.get_numbuttons()
        for button in JOY_FIRE_BUTTONS:
            if button < buttons and joystick.get_button(button):
                actions.add(prefix + "fire")
                if player == 0:
                    actions.add("confirm")
        for button in JOY_CONFIRM_BUTTONS:
            if button < buttons and joystick.get_button(button):
                actions.add("confirm")
        for button in JOY_PAUSE_BUTTONS:
            if button < buttons and joystick.get_button(button):
                actions.add("pause")
        return actions

    def snapshot(self) -> InputSnapshot:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.quit_requested = True
            elif event.type in (pygame.JOYDEVICEADDED, pygame.JOYDEVICEREMOVED):
                self._joystick_count = -1
        self._refresh_joysticks()

        current: set[str] = self._collect_keyboard()
        for index, joystick in enumerate(self.joysticks):
            if index < 2:
                current.update(self._collect_joystick(joystick, index))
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
