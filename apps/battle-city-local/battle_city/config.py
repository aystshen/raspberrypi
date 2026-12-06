"""Game constants shared by the logic and renderer."""

from __future__ import annotations

from dataclasses import dataclass

TICK_RATE = 60
FIELD = 208
GRID = 26
CELL = 8
WINDOW_WIDTH = 480
WINDOW_HEIGHT = 320

UP = 0
RIGHT = 1
DOWN = 2
LEFT = 3
DIRECTIONS = ((0, -1), (1, 0), (0, 1), (-1, 0))

EMPTY = 0
BRICK = 1
STEEL = 2
WATER = 3
FOREST = 4
ICE = 5
BASE = 6
BASE_DEAD = 7

MAP_CHARS = {
    " ": EMPTY,
    "#": BRICK,
    "@": STEEL,
    "~": WATER,
    "%": FOREST,
    "-": ICE,
    "E": BASE,
}

PLAYER_SPEED = 0.75
BULLET_SPEED = 2.0
FAST_BULLET_SPEED = 4.0
PLAYER_START_LIVES = 3
ENEMIES_PER_STAGE = 20
STAGE_COUNT = 35
MAX_ENEMIES_1P = 4
MAX_ENEMIES_2P = 6
SPAWN_SHIELD_TICKS = 192
POWERUP_SHIELD_TICKS = 640
FREEZE_TICKS = 640
SHOVEL_TICKS = 1280
ICE_SLIDE_PIXELS = 28
RESPAWN_TICKS = 60
BONUS_ENEMY_INDEXES = frozenset((3, 10, 17))
BONUS_ENEMY_ORDER = ("basic", "fast", "power", "armor")

PLAYER_SPAWNS = ((64.0, 192.0), (128.0, 192.0))
ENEMY_SPAWNS = ((0.0, -16.0), (96.0, -16.0), (192.0, -16.0))

POWERUP_TYPES = ("helmet", "clock", "shovel", "star", "grenade", "tank")
POWERUP_WEIGHTS = (1, 1, 1, 2, 2, 1)
POWERUP_POINTS = 500
PLAYER_POINTS = {"basic": 100, "fast": 200, "power": 300, "armor": 400}


@dataclass(frozen=True)
class EnemySpec:
    name: str
    speed: float
    hp: int
    score: int
    body: tuple[int, int, int]
    light: tuple[int, int, int]
    dark: tuple[int, int, int]
    fast_bullet: bool = False


ENEMY_TYPES = {
    "basic": EnemySpec(
        "basic", 0.5, 1, 100, (201, 205, 210), (242, 243, 244), (96, 104, 111)
    ),
    "fast": EnemySpec(
        "fast", 1.0, 1, 200, (184, 203, 224), (237, 245, 255), (76, 96, 116)
    ),
    "power": EnemySpec(
        "power",
        0.5,
        1,
        300,
        (115, 184, 90),
        (199, 240, 168),
        (41, 77, 39),
        True,
    ),
    "armor": EnemySpec(
        "armor", 0.5, 4, 400, (216, 197, 141), (255, 240, 189), (117, 104, 60)
    ),
}

PLAYER_PALETTE = {
    "body": (231, 185, 56),
    "light": (255, 241, 160),
    "dark": (116, 84, 28),
    "tread": (79, 61, 26),
}

WHITE = (244, 240, 223)
YELLOW = (242, 201, 76)
RED = (214, 62, 45)
GREEN = (114, 184, 108)
MUTED = (138, 145, 140)


def stage_number(value: int) -> int:
    return ((int(value) - 1) % STAGE_COUNT + STAGE_COUNT) % STAGE_COUNT + 1


def spawn_interval(stage: int, player_count: int = 1) -> int:
    base = 190 - 4 * min(stage_number(stage), STAGE_COUNT)
    return max(42, base - (20 if player_count == 2 else 0))


def enemy_queue(stage: int, stage_enemies: list[list[int]]) -> list[str]:
    mix = stage_enemies[stage_number(stage) - 1]
    queue: list[str] = []
    for enemy_type, count in zip(BONUS_ENEMY_ORDER, mix):
        queue.extend([enemy_type] * count)
    return queue
