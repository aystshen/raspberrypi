"""State machine and hit boxes for the 480x320 touchscreen."""

from __future__ import annotations

import math

FIELD_RECT = (8, 4, 312, 312)
PAUSE_RECT = (428, 30, 38, 22)
EXIT_RECT = (188, 210, 104, 28)
ONE_PLAYER_RECT = (188, 170, 116, 26)
TWO_PLAYERS_RECT = (188, 198, 128, 26)
DRAG_THRESHOLD = 14.0
TAP_MAX_SECONDS = 0.45


def contains(rect: tuple[int, int, int, int], position: tuple[int, int]) -> bool:
    x, y = position
    left, top, width, height = rect
    return left <= x < left + width and top <= y < top + height


class TouchGesture:
    def __init__(self) -> None:
        self.active = False
        self.start_x = 0.0
        self.start_y = 0.0
        self.x = 0.0
        self.y = 0.0
        self.started_at = 0.0

    def down(self, x: float, y: float, timestamp: float) -> None:
        self.active = True
        self.start_x = x
        self.start_y = y
        self.x = x
        self.y = y
        self.started_at = timestamp

    def move(self, x: float, y: float) -> None:
        if self.active:
            self.x = x
            self.y = y

    def up(
        self, x: float, y: float, timestamp: float
    ) -> tuple[int, int] | None:
        if not self.active:
            return None
        self.move(x, y)
        distance = math.hypot(self.x - self.start_x, self.y - self.start_y)
        duration = timestamp - self.started_at
        tap = (
            distance < DRAG_THRESHOLD
            and 0.0 <= duration <= TAP_MAX_SECONDS
        )
        position = (round(self.x), round(self.y)) if tap else None
        self.cancel()
        return position

    def direction(self) -> str | None:
        if not self.active:
            return None
        dx = self.x - self.start_x
        dy = self.y - self.start_y
        if max(abs(dx), abs(dy)) < DRAG_THRESHOLD:
            return None
        if abs(dx) >= abs(dy):
            return "right" if dx > 0 else "left"
        return "down" if dy > 0 else "up"

    def cancel(self) -> None:
        self.active = False
