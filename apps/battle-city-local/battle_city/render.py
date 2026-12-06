"""Pygame renderer for the 480x320 native edition."""

from __future__ import annotations

import math

import pygame

from .config import (
    BASE,
    BASE_DEAD,
    BRICK,
    CELL,
    DOWN,
    ENEMY_TYPES,
    FIELD,
    FOREST,
    GRID,
    ICE,
    PLAYER_PALETTE,
    PLAYER_POINTS,
    STEEL,
    UP,
    WATER,
    WINDOW_HEIGHT,
    WINDOW_WIDTH,
)
from .game import CLEAR, GAME_OVER, INTRO, PAUSE, TITLE, Enemy, Game, Player
from .touch_input import EXIT_RECT, PAUSE_RECT

GLYPHS = {
    " ": ("00000", "00000", "00000", "00000", "00000", "00000", "00000"),
    "A": ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    "B": ("11110", "10001", "10001", "11110", "10001", "10001", "11110"),
    "C": ("01111", "10000", "10000", "10000", "10000", "10000", "01111"),
    "D": ("11110", "10001", "10001", "10001", "10001", "10001", "11110"),
    "E": ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
    "F": ("11111", "10000", "10000", "11110", "10000", "10000", "10000"),
    "G": ("01111", "10000", "10000", "10111", "10001", "10001", "01110"),
    "H": ("10001", "10001", "10001", "11111", "10001", "10001", "10001"),
    "I": ("11111", "00100", "00100", "00100", "00100", "00100", "11111"),
    "J": ("00111", "00010", "00010", "00010", "10010", "10010", "01100"),
    "K": ("10001", "10010", "10100", "11000", "10100", "10010", "10001"),
    "L": ("10000", "10000", "10000", "10000", "10000", "10000", "11111"),
    "M": ("10001", "11011", "10101", "10101", "10001", "10001", "10001"),
    "N": ("10001", "11001", "10101", "10011", "10001", "10001", "10001"),
    "O": ("01110", "10001", "10001", "10001", "10001", "10001", "01110"),
    "P": ("11110", "10001", "10001", "11110", "10000", "10000", "10000"),
    "Q": ("01110", "10001", "10001", "10001", "10101", "10010", "01101"),
    "R": ("11110", "10001", "10001", "11110", "10100", "10010", "10001"),
    "S": ("01111", "10000", "10000", "01110", "00001", "00001", "11110"),
    "T": ("11111", "00100", "00100", "00100", "00100", "00100", "00100"),
    "U": ("10001", "10001", "10001", "10001", "10001", "10001", "01110"),
    "V": ("10001", "10001", "10001", "10001", "10001", "01010", "00100"),
    "W": ("10001", "10001", "10001", "10101", "10101", "11011", "10001"),
    "X": ("10001", "10001", "01010", "00100", "01010", "10001", "10001"),
    "Y": ("10001", "10001", "01010", "00100", "00100", "00100", "00100"),
    "Z": ("11111", "00001", "00010", "00100", "01000", "10000", "11111"),
    "0": ("01110", "10001", "10011", "10101", "11001", "10001", "01110"),
    "1": ("00100", "01100", "00100", "00100", "00100", "00100", "01110"),
    "2": ("01110", "10001", "00001", "00010", "00100", "01000", "11111"),
    "3": ("11110", "00001", "00001", "01110", "00001", "00001", "11110"),
    "4": ("00010", "00110", "01010", "10010", "11111", "00010", "00010"),
    "5": ("11111", "10000", "10000", "11110", "00001", "00001", "11110"),
    "6": ("01110", "10000", "10000", "11110", "10001", "10001", "01110"),
    "7": ("11111", "00001", "00010", "00100", "01000", "01000", "01000"),
    "8": ("01110", "10001", "10001", "01110", "10001", "10001", "01110"),
    "9": ("01110", "10001", "10001", "01111", "00001", "00001", "01110"),
    "-": ("00000", "00000", "00000", "11111", "00000", "00000", "00000"),
    ":": ("00000", "00100", "00100", "00000", "00100", "00100", "00000"),
    ".": ("00000", "00000", "00000", "00000", "00000", "00110", "00110"),
    "/": ("00001", "00010", "00010", "00100", "01000", "01000", "10000"),
    "*": ("00000", "10101", "01110", "11111", "01110", "10101", "00000"),
    "+": ("00000", "00100", "00100", "11111", "00100", "00100", "00000"),
    "!": ("00100", "00100", "00100", "00100", "00100", "00000", "00100"),
    "?": ("01110", "10001", "00001", "00010", "00100", "00000", "00100"),
    "<": ("00010", "00100", "01000", "10000", "01000", "00100", "00010"),
    ">": ("01000", "00100", "00010", "00001", "00010", "00100", "01000"),
}

BLACK = (3, 3, 3)
PANEL = (8, 11, 12)
PANEL_BORDER = (64, 72, 74)
CREAM = (244, 240, 223)
GOLD = (242, 182, 58)
RED = (196, 85, 51)
GREEN = (85, 163, 91)
BLUE = (81, 169, 202)
MUTED = (126, 132, 128)


def text_width(text: str, scale: int = 1) -> int:
    return max(0, len(str(text)) * 6 * scale - scale)


def draw_text(
    surface: pygame.Surface,
    text: str,
    x: int,
    y: int,
    color: tuple[int, int, int] = CREAM,
    scale: int = 1,
    align: str = "left",
    shadow: tuple[int, int, int] | None = None,
) -> int:
    value = str(text).upper()
    width = text_width(value, scale)
    origin_x = int(x)
    if align == "center":
        origin_x -= width // 2
    elif align == "right":
        origin_x -= width
    if shadow:
        draw_text(surface, value, origin_x + scale, y + scale, shadow, scale)
    for index, char in enumerate(value):
        glyph = GLYPHS.get(char, GLYPHS["?"])
        glyph_x = origin_x + index * 6 * scale
        for gy, row in enumerate(glyph):
            for gx, bit in enumerate(row):
                if bit == "1":
                    surface.fill(color, (glyph_x + gx * scale, y + gy * scale, scale, scale))
    return width


def draw_panel(
    surface: pygame.Surface,
    rect: pygame.Rect,
    fill: tuple[int, int, int] = PANEL,
    border: tuple[int, int, int] = PANEL_BORDER,
) -> None:
    pygame.draw.rect(surface, border, rect)
    pygame.draw.rect(surface, fill, rect.inflate(-2, -2))


def draw_mini_tank(
    surface: pygame.Surface, x: int, y: int, color: tuple[int, int, int], frame: int = 0
) -> None:
    surface.fill((27, 27, 27), (x, y + 1, 2, 6))
    surface.fill((27, 27, 27), (x + 6, y + 1, 2, 6))
    surface.fill(color, (x + 2, y + 2, 4, 5))
    surface.fill(color, (x + 3, y, 2, 3))
    surface.fill((74, 74, 74), (x + 2 + (frame % 2), y + 4, 4, 1))


def draw_terrain_cell(
    surface: pygame.Surface, tile: int, x: int, y: int, tick: int, col: int, row: int
) -> None:
    if tile == BRICK:
        surface.fill((57, 21, 15), (x, y, 8, 8))
        surface.fill((180, 74, 45), (x, y, 3, 3))
        surface.fill((180, 74, 45), (x + 4, y, 3, 3))
        surface.fill((180, 74, 45), (x, y + 4, 1, 3))
        surface.fill((180, 74, 45), (x + 2, y + 4, 3, 3))
        surface.fill((180, 74, 45), (x + 6, y + 4, 1, 3))
        surface.fill((220, 112, 73), (x, y, 3, 1))
        surface.fill((220, 112, 73), (x + 4, y, 3, 1))
        surface.fill((220, 112, 73), (x + 2, y + 4, 3, 1))
    elif tile == STEEL:
        surface.fill((98, 106, 114), (x, y, 8, 8))
        surface.fill((185, 194, 201), (x, y, 7, 1))
        surface.fill((185, 194, 201), (x, y, 1, 7))
        surface.fill((59, 66, 72), (x + 1, y + 7, 7, 1))
        surface.fill((59, 66, 72), (x + 7, y + 1, 1, 7))
        surface.fill((229, 234, 237), (x + 1, y + 1, 2, 2))
        surface.fill((135, 145, 152), (x + 4, y + 4, 3, 3))
    elif tile == WATER:
        surface.fill((16, 45, 104), (x, y, 8, 8))
        phase = (tick // 12 + col * 2 + row) % 8
        for wave in range(2):
            wy = y + (phase + wave * 4) % 8
            surface.fill((39, 88, 162), (x + 1, wy, 3, 1))
            surface.fill((39, 88, 162), (x + 5, (wy + 2) % 8 + y, 2, 1))
        surface.fill((97, 161, 210), (x + 2, y + ((phase + 3) % 8), 2, 1))
    elif tile == ICE:
        surface.fill((155, 205, 219), (x, y, 8, 8))
        surface.fill((229, 247, 251), (x + 1, y + 1, 4, 1))
        surface.fill((229, 247, 251), (x + 3, y + 2, 1, 2))
        surface.fill((229, 247, 251), (x + 5, y + 4, 2, 1))
        surface.fill((106, 167, 185), (x + 1, y + 5, 2, 1))
        surface.fill((106, 167, 185), (x + 5, y + 1, 1, 2))
    elif tile == FOREST:
        surface.fill((12, 44, 18), (x, y, 8, 8))
        surface.fill((30, 90, 37), (x + 1, y + 1, 3, 3))
        surface.fill((30, 90, 37), (x + 4, y + 3, 3, 3))
        surface.fill((51, 131, 58), (x + 2, y + 1, 1, 2))
        surface.fill((51, 131, 58), (x + 5, y + 3, 1, 2))
        surface.fill((7, 33, 11), (x + 3, y + 6, 2, 1))


def draw_eagle(surface: pygame.Surface, x: int, y: int, alive: bool, tick: int = 0) -> None:
    if not alive:
        surface.fill((40, 40, 40), (x + 2, y + 3, 12, 10))
        surface.fill((119, 115, 107), (x + 4, y + 5, 8, 3))
        surface.fill((119, 115, 107), (x + 6, y + 8, 4, 3))
        surface.fill((178, 74, 54), (x + 3, y + 11, 10, 2))
        surface.fill((19, 19, 19), (x + 7, y + 4, 2, 6))
        return
    surface.fill((43, 42, 38), (x + 4, y + 1, 8, 2))
    surface.fill((216, 212, 199), (x + 2, y + 3, 12, 2))
    surface.fill((216, 212, 199), (x + 1, y + 5, 14, 3))
    surface.fill((167, 163, 151), (x + 4, y + 3, 8, 3))
    surface.fill((167, 163, 151), (x + 3, y + 6, 10, 5))
    surface.fill((240, 232, 207), (x + 6, y + 2, 4, 3))
    surface.fill((211, 168, 49), (x + 7, y + 4, 2, 2))
    surface.fill((23, 23, 23), (x + 5, y + 3, 1, 1))
    surface.fill((23, 23, 23), (x + 10, y + 3, 1, 1))
    surface.fill((232, 217, 168), (x + 4, y + 9, 2, 3))
    surface.fill((232, 217, 168), (x + 10, y + 9, 2, 3))
    surface.fill((105, 101, 92), (x + 3, y + 12, 10, 3))
    surface.fill((255, 243, 186) if (tick // 30) % 2 else (170, 154, 92), (x + 7, y + 1, 2, 1))


def draw_bullet(surface: pygame.Surface, x: int, y: int, direction: int, powerful: bool) -> None:
    surface.fill((186, 184, 178), (x, y, 4, 4))
    surface.fill((255, 227, 92) if powerful else (248, 247, 238), (x + 1, y + 1, 2, 2))
    surface.fill((79, 76, 71), (x + 1, y, 2, 1) if direction in (UP, DOWN) else (x, y + 1, 1, 2))


def draw_shield(surface: pygame.Surface, x: int, y: int, tick: int) -> None:
    color = (251, 251, 241) if (tick // 4) % 2 == 0 else (114, 216, 255)
    px, py = x - 2, y - 2
    for rect in (
        (px, py, 5, 1),
        (px, py, 1, 5),
        (px + 17, py, 5, 1),
        (px + 21, py, 1, 5),
        (px, py + 19, 5, 1),
        (px, py + 15, 1, 5),
        (px + 17, py + 19, 5, 1),
        (px + 21, py + 15, 1, 5),
    ):
        surface.fill(color, rect)
    if (tick // 4) % 3 == 0:
        surface.fill(color, (px + 8, py - 1, 2, 2))
        surface.fill(color, (px + 16, py + 3, 2, 2))
        surface.fill(color, (px + 3, py + 10, 2, 2))


def draw_spawn_star(surface: pygame.Surface, x: int, y: int, tick: int) -> None:
    center_x, center_y = int(x) + 8, int(y) + 8
    phase = (tick // 5) % 4
    radius = (2, 4, 6, 4)[phase]
    surface.fill((245, 242, 221), (center_x - 1, center_y - radius, 2, radius * 2))
    surface.fill((245, 242, 221), (center_x - radius, center_y - 1, radius * 2, 2))
    surface.fill((242, 182, 50), (center_x - 2, center_y - 2, 4, 4))


def draw_powerup(surface: pygame.Surface, x: int, y: int, kind: str, tick: int) -> None:
    outline = (247, 242, 220) if (tick // 8) % 2 == 0 else (233, 169, 61)
    surface.fill((17, 16, 14), (x, y, 16, 16))
    surface.fill(outline, (x, y, 16, 1))
    surface.fill(outline, (x, y + 15, 16, 1))
    surface.fill(outline, (x, y, 1, 16))
    surface.fill(outline, (x + 15, y, 1, 16))
    if kind == "star":
        surface.fill((244, 196, 49), (x + 7, y + 2, 2, 12))
        surface.fill((244, 196, 49), (x + 2, y + 7, 12, 2))
        surface.fill((244, 196, 49), (x + 4, y + 4, 8, 8))
        surface.fill((255, 242, 161), (x + 7, y + 4, 2, 5))
    elif kind == "helmet":
        surface.fill((75, 189, 187), (x + 3, y + 3, 10, 3))
        surface.fill((75, 189, 187), (x + 2, y + 6, 12, 5))
        surface.fill((75, 189, 187), (x + 4, y + 11, 8, 2))
        surface.fill((213, 255, 255), (x + 5, y + 4, 6, 1))
    elif kind == "clock":
        surface.fill((236, 234, 224), (x + 4, y + 2, 8, 12))
        surface.fill((236, 234, 224), (x + 2, y + 4, 12, 8))
        surface.fill((35, 35, 34), (x + 7, y + 5, 2, 5))
        surface.fill((35, 35, 34), (x + 8, y + 9, 3, 2))
    elif kind == "shovel":
        surface.fill((156, 107, 56), (x + 8, y + 2, 2, 8))
        surface.fill((156, 107, 56), (x + 5, y + 2, 7, 2))
        surface.fill((199, 197, 184), (x + 5, y + 9, 6, 4))
        surface.fill((199, 197, 184), (x + 6, y + 12, 4, 2))
    elif kind == "grenade":
        surface.fill((17, 17, 17), (x + 4, y + 5, 8, 8))
        surface.fill((17, 17, 17), (x + 5, y + 3, 6, 11))
        surface.fill((93, 93, 89), (x + 6, y + 4, 3, 2))
        surface.fill((191, 125, 45), (x + 10, y + 2, 3, 1))
    else:
        surface.fill((128, 183, 95), (x + 2, y + 10, 2, 4))
        surface.fill((128, 183, 95), (x + 12, y + 10, 2, 4))
        surface.fill((128, 183, 95), (x + 4, y + 6, 8, 6))
        surface.fill((128, 183, 95), (x + 7, y + 3, 2, 6))
        surface.fill((214, 240, 187), (x + 6, y + 4, 2, 3))


def draw_explosion(surface: pygame.Surface, effect, tick: int) -> None:
    age = min(1.0, (tick - effect.start) / effect.duration)
    px, py = int(effect.x), int(effect.y)
    if effect.kind == "spark":
        radius = 1 + int(age * 4)
        color = (255, 244, 199) if age < 0.6 else (138, 131, 118)
        surface.fill(color, (px - radius, py - 1, radius * 2, 2))
        surface.fill(color, (px - 1, py - radius, 2, radius * 2))
        if effect.seed % 2 == 0:
            surface.fill((242, 174, 54), (px - 3, py - 3, 2, 2))
            surface.fill((242, 174, 54), (px + 2, py + 1, 2, 2))
        return
    size = effect.size or 16
    center_x, center_y = px + size / 2, py + size / 2
    count = 22 if size > 20 else 11
    radius = (size / 2) * (0.35 + age * 0.9)
    for index in range(count):
        angle = (index / count) * math.tau + (effect.seed % 17) * 0.12
        spread = radius * (0.55 + ((effect.seed * (index + 3)) % 9) / 12)
        bx = center_x + math.cos(angle) * spread
        by = center_y + math.sin(angle) * spread
        block = 4 if index % 4 == 0 else 3
        if age < 0.28:
            color = (255, 248, 204) if index % 3 == 0 else (247, 195, 63)
        elif age < 0.7:
            color = (255, 221, 100) if index % 3 == 0 else (228, 108, 37)
        else:
            color = (168, 74, 34) if index % 2 == 0 else (108, 102, 96)
        surface.fill(color, (int(bx) - block // 2, int(by) - block // 2, block, block))
    if age < 0.35:
        surface.fill((255, 248, 215), (int(center_x) - 4, int(center_y) - 4, 8, 8))


def draw_flag(surface: pygame.Surface, x: int, y: int, stage: int) -> None:
    surface.fill((123, 125, 120), (x, y, 1, 15))
    surface.fill((214, 212, 200), (x + 1, y + 1, 14, 9))
    surface.fill((26, 26, 24), (x + 2, y + 2, 12, 7))
    draw_text(surface, str(stage), x + 3, y + 2, CREAM, 1)


class Renderer:
    def __init__(self, screen: pygame.Surface) -> None:
        self.screen = screen
        self.world = pygame.Surface((FIELD, FIELD))
        self.world_rect = pygame.Rect(8, 4, 312, 312)
        self.hud_rect = pygame.Rect(328, 4, 144, 312)
        self.tank_cache: dict[tuple, pygame.Surface] = {}
        self.overlay = pygame.Surface((WINDOW_WIDTH, WINDOW_HEIGHT), pygame.SRCALPHA)

    def tank_sprite(self, tank: Player | Enemy, frame: int) -> pygame.Surface:
        palette = self.palette(tank)
        key = (
            tank.dir,
            palette["body"],
            palette["light"],
            palette["dark"],
            palette["tread"],
            frame,
            getattr(tank, "flash", 0) > 0,
            getattr(tank, "bonus", False),
        )
        if key in self.tank_cache:
            return self.tank_cache[key]
        if isinstance(tank, Player):
            body = palette["body"]
            light = palette["light"]
            dark = palette["dark"]
            tread = palette["tread"]
        else:
            spec = ENEMY_TYPES[tank.type]
            flash = tank.flash > 0
            bonus_red = tank.bonus and frame % 2 == 0
            body = (255, 255, 255) if flash else ((229, 82, 66) if bonus_red else spec.body)
            light = (255, 255, 255) if flash else ((255, 210, 201) if bonus_red else spec.light)
            dark = (216, 216, 216) if flash else ((125, 25, 24) if bonus_red else spec.dark)
            tread = (184, 184, 184) if flash else palette["tread"]
        sprite = pygame.Surface((16, 16), pygame.SRCALPHA)
        sprite.fill(tread, (0, 1, 4, 15))
        sprite.fill(tread, (12, 1, 4, 15))
        for ty in range(1, 16, 3):
            if ((ty + 7) // 3 + frame) % 2 == 0:
                sprite.fill(dark, (0, ty, 4, 1))
                sprite.fill(dark, (12, ty, 4, 1))
        sprite.fill((26, 24, 19), (0, 1, 1, 15))
        sprite.fill((26, 24, 19), (15, 1, 1, 15))
        sprite.fill(dark, (3, 2, 10, 13))
        sprite.fill(body, (4, 2, 8, 12))
        sprite.fill(light, (5, 3, 6, 4))
        sprite.fill(light, (5, 12, 6, 1))
        sprite.fill(dark, (5, 4, 6, 6))
        sprite.fill(body, (6, 4, 4, 5))
        sprite.fill(light, (7, 5, 2, 2))
        sprite.fill(dark, (6, 0, 4, 7))
        sprite.fill(body, (7, 0, 2, 7))
        sprite.fill(light, (8, 0, 1, 5))
        sprite.fill(dark, (2, 15, 12, 1))
        rotated = pygame.transform.rotate(sprite, -90 * tank.dir)
        self.tank_cache[key] = rotated
        return rotated

    @staticmethod
    def palette(tank: Player | Enemy) -> dict:
        if isinstance(tank, Player):
            return PLAYER_PALETTE
        spec = ENEMY_TYPES[tank.type]
        return {
            "body": spec.body,
            "light": spec.light,
            "dark": spec.dark,
            "tread": (79, 77, 70),
        }

    def render(self, game: Game) -> None:
        if game.mode == TITLE:
            self.render_title(game)
            return
        self.render_world(game)
        if game.mode == INTRO:
            self.render_intro(game)
        elif game.mode == PAUSE:
            self.render_pause(game)
        elif game.mode == CLEAR:
            self.render_clear(game)
        elif game.mode == GAME_OVER:
            self.render_game_over(game)

    def render_world(self, game: Game) -> None:
        self.screen.fill(BLACK)
        pygame.draw.rect(self.screen, (112, 114, 106), (5, 1, 318, 318))
        pygame.draw.rect(self.screen, (22, 23, 20), (7, 3, 314, 314))
        self.render_field(game)
        self.screen.blit(pygame.transform.scale(self.world, (312, 312)), (8, 4))
        self.render_hud(game)
        draw_text(self.screen, f"STAGE {game.stage:02d}", 328 + 72, 296, MUTED, 1, "center")

    def render_field(self, game: Game) -> None:
        self.world.fill((0, 0, 0))
        blink_shovel = (
            game.shovel_ticks > 0
            and game.shovel_ticks < 240
            and (game.tick // 32) % 2 == 0
        )
        for row in range(GRID):
            for col in range(GRID):
                tile = game.cells[row * GRID + col]
                if blink_shovel and (col, row) in game.shovel_map:
                    tile = game.shovel_map[(col, row)]
                if tile in (0, FOREST, BASE, BASE_DEAD):
                    continue
                draw_terrain_cell(self.world, tile, col * CELL, row * CELL, game.tick, col, row)
        draw_eagle(self.world, game.base[0] * CELL, game.base[1] * CELL, game.base_alive, game.tick)

        for effect in game.effects:
            if effect.kind == "spawn":
                draw_spawn_star(self.world, int(effect.x), int(effect.y), game.tick)
        if game.powerup:
            draw_powerup(
                self.world,
                int(game.powerup.x),
                int(game.powerup.y),
                game.powerup.type,
                game.tick,
            )

        for player in game.players:
            if not player.active:
                continue
            self.world.blit(self.tank_sprite(player, (game.tick // 8) % 2), (int(player.x), int(player.y)))
            if player.tier:
                for index in range(player.tier):
                    self.world.fill((255, 240, 160), (int(player.x) + 3 + index * 4, int(player.y) + 13, 2, 2))
            if player.shield > 0:
                draw_shield(self.world, int(player.x), int(player.y), game.tick)
            if player.stun > 0 and (game.tick // 4) % 2 == 0:
                self.world.fill((255, 255, 255), (int(player.x), int(player.y), 16, 16))

        for enemy in game.enemies:
            if enemy.dead:
                continue
            self.world.blit(self.tank_sprite(enemy, (game.tick // 8) % 2), (int(enemy.x), int(enemy.y)))

        for bullet in game.bullets:
            if not bullet.dead:
                draw_bullet(self.world, int(bullet.x), int(bullet.y), bullet.dir, bullet.power)

        for effect in game.effects:
            if effect.kind in ("explosion", "spark"):
                draw_explosion(self.world, effect, game.tick)

        for row in range(GRID):
            for col in range(GRID):
                if game.cells[row * GRID + col] == FOREST:
                    draw_terrain_cell(self.world, FOREST, col * CELL, row * CELL, game.tick, col, row)

        for effect in game.effects:
            if effect.kind != "text":
                continue
            age = min(1.0, (game.tick - effect.start) / effect.duration)
            draw_text(
                self.world,
                effect.text,
                int(effect.x),
                int(effect.y - int(age * 12)),
                (248, 243, 223),
                1,
                "center",
                (18, 17, 14),
            )

    def render_hud(self, game: Game) -> None:
        draw_panel(self.screen, self.hud_rect)
        x = self.hud_rect.x + 8
        draw_text(self.screen, "HI", x, 12, MUTED, 1)
        draw_text(self.screen, game.high_score_text(), x, 22, GOLD, 2)
        draw_text(self.screen, "SCORE", x, 44, MUTED, 1)
        draw_text(self.screen, game.score_text(), x, 54, CREAM, 2)
        draw_text(self.screen, "STAGE", x, 78, MUTED, 1)
        draw_text(self.screen, game.stage_text(), x, 88, CREAM, 2)
        draw_flag(self.screen, self.hud_rect.right - 22, 10, game.stage)
        pause_rect = pygame.Rect(*PAUSE_RECT)
        draw_panel(self.screen, pause_rect, (24, 33, 36), BLUE)
        draw_text(
            self.screen,
            "II",
            pause_rect.centerx,
            pause_rect.centery - 3,
            CREAM,
            2,
            "center",
        )

        remaining = max(0, 20 - game.killed)
        draw_text(self.screen, "ENEMY", x, 116, MUTED, 1)
        for index in range(remaining):
            col = index % 4
            row = index // 4
            color = spec_body(game, index)
            draw_mini_tank(
                self.screen,
                x + col * 13,
                128 + row * 13,
                color,
                (game.tick // 8) % 2,
            )

        for player in game.players:
            base_y = 204 + player.id * 46
            color = GOLD if player.id == 0 else BLUE
            draw_text(self.screen, "1P" if player.id == 0 else "2P", x, base_y, color, 1)
            draw_text(self.screen, f"x{player.lives}", x + 22, base_y, CREAM, 1)
            for index in range(min(player.lives, 4)):
                draw_mini_tank(
                    self.screen,
                    x + 4 + index * 13,
                    base_y + 11,
                    GOLD if player.id == 0 else BLUE,
                    (game.tick // 8) % 2,
                )
            if player.lives > 4:
                draw_text(self.screen, f"+{player.lives - 4}", x + 70, base_y + 11, MUTED, 1)

        draw_text(self.screen, "SWIPE=MOVE", x, 270, MUTED, 1)
        draw_text(self.screen, "TAP=FIRE", x, 280, MUTED, 1)

    def render_title(self, game: Game) -> None:
        self.screen.fill(BLACK)
        self.screen.fill((94, 92, 84), (0, 0, WINDOW_WIDTH, 1))
        self.screen.fill((94, 92, 84), (0, WINDOW_HEIGHT - 1, WINDOW_WIDTH, 1))
        for x in range(16, WINDOW_WIDTH, 32):
            self.screen.fill((17, 18, 16), (x, 24, 1, 272))
        draw_text(self.screen, "HI-SCORE", 36, 14, CREAM, 1)
        draw_text(self.screen, game.high_score_text(), 100, 14, GOLD, 1)
        draw_text(self.screen, "BATTLE", 240, 36, RED, 5, "center")
        draw_text(self.screen, "CITY", 240, 82, RED, 5, "center")
        self.screen.fill((58, 43, 22), (90, 132, 300, 1))
        draw_text(self.screen, "NAMCO 1985 - LOCAL EDITION", 240, 140, MUTED, 1, "center")

        for index, label in enumerate(("1 PLAYER", "2 PLAYERS")):
            color = GOLD if game.menu_index == index else (163, 163, 155)
            draw_text(self.screen, label, 238, 180 + index * 28, color, 2, "left")
        if (game.tick // 8) % 2 == 0:
            draw_text(self.screen, ">", 200, 180 + game.menu_index * 28, GOLD, 2)
        draw_text(self.screen, "TAP OR PRESS ENTER", 240, 248, CREAM, 1, "center")
        draw_text(self.screen, "480x320 / RASPBERRY PI 5", 240, 272, MUTED, 1, "center")
        draw_text(self.screen, "TAP MENU - SWIPE MOVE - TAP FIRE", 240, 292, MUTED, 1, "center")

    def render_intro(self, game: Game) -> None:
        progress = min(1.0, game.intro_ticks / 120)
        gray_width = 128
        if progress < 0.3:
            gray_width = int((progress / 0.3) * 128)
        elif progress > 0.72:
            gray_width = int((1 - (progress - 0.72) / 0.28) * 128)
        self.overlay.fill((0, 0, 0, 0))
        self.overlay.fill((116, 116, 112), (0, 0, gray_width, WINDOW_HEIGHT))
        self.overlay.fill((116, 116, 112), (WINDOW_WIDTH - gray_width, 0, gray_width, WINDOW_HEIGHT))
        self.screen.blit(self.overlay, (0, 0))
        if 0.3 <= progress <= 0.72:
            self.screen.fill((116, 116, 112))
            draw_text(self.screen, "STAGE", 240, 100, (17, 17, 15), 3, "center")
            draw_text(self.screen, game.stage_text(), 240, 134, (17, 17, 15), 3, "center")

    def render_pause(self, game: Game) -> None:
        self.overlay.fill((0, 0, 0, 170))
        self.screen.blit(self.overlay, (0, 0))
        if (game.tick // 30) % 2 == 0:
            draw_text(self.screen, "PAUSE", 240, 124, RED, 3, "center")
        draw_text(self.screen, "TAP TO RESUME", 240, 174, CREAM, 1, "center")
        exit_rect = pygame.Rect(*EXIT_RECT)
        draw_panel(self.screen, exit_rect, (40, 19, 17), RED)
        draw_text(
            self.screen,
            "EXIT",
            exit_rect.centerx,
            exit_rect.centery - 3,
            CREAM,
            2,
            "center",
        )

    def render_clear(self, game: Game) -> None:
        if game.clear_ticks < 18:
            return
        self.screen.fill(BLACK)
        draw_text(self.screen, "STAGE CLEAR", 240, 24, GOLD, 3, "center")
        draw_text(self.screen, f"STAGE {game.stage:02d}", 40, 72, CREAM, 1)
        draw_text(self.screen, f"SCORE {game.score_text()}", 440, 72, CREAM, 1, "right")
        rows = ("basic", "fast", "power", "armor")
        draw_text(self.screen, "TYPE", 90, 106, MUTED, 1)
        draw_text(self.screen, "KILL", 280, 106, MUTED, 1, "right")
        draw_text(self.screen, "POINTS", 400, 106, MUTED, 1, "right")
        for index, enemy_type in enumerate(rows):
            y = 126 + index * 24
            draw_text(self.screen, enemy_type.upper(), 90, y, CREAM, 1)
            draw_text(self.screen, f"{game.kill_counts[enemy_type]:02d}", 280, y, CREAM, 1, "right")
            draw_text(
                self.screen,
                f"{game.kill_counts[enemy_type] * PLAYER_POINTS[enemy_type]}",
                400,
                y,
                CREAM,
                1,
                "right",
            )
        draw_text(self.screen, f"TOTAL {game.killed:02d}", 240, 238, GOLD, 2, "center")
        if (game.tick // 40) % 2 == 0:
            draw_text(self.screen, "NEXT STAGE", 240, 280, CREAM, 1, "center")

    def render_game_over(self, game: Game) -> None:
        self.overlay.fill((0, 0, 0, 190))
        self.screen.blit(self.overlay, (0, 0))
        if (game.tick // 36) % 2 == 0:
            draw_text(self.screen, "GAME OVER", 240, 110, RED, 4, "center")
        draw_text(self.screen, f"HI-SCORE {game.high_score_text()}", 240, 170, CREAM, 1, "center")
        draw_text(self.screen, f"SCORE {game.score_text()}", 240, 188, MUTED, 1, "center")
        draw_text(self.screen, "TAP / PRESS ENTER", 240, 238, CREAM, 1, "center")


def spec_body(game: Game, index: int) -> tuple[int, int, int]:
    if index < game.spawned:
        return (186, 190, 193)
    return (130, 137, 140)
