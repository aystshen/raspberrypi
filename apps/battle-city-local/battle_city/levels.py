"""Stage data loaded from the shared Battle City level export."""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

from .config import BASE, CELL, GRID, MAP_CHARS, STEEL

DATA_PATH = Path(__file__).resolve().parent.parent / "data" / "levels.json"


@lru_cache(maxsize=1)
def load_data() -> dict:
    with DATA_PATH.open("r", encoding="utf-8") as handle:
        return json.load(handle)


def stage_maps() -> list[str]:
    return load_data()["stage_maps"]


def stage_enemies() -> list[list[int]]:
    return load_data()["stage_enemies"]


def parse_stage(stage: int) -> tuple[bytearray, tuple[int, int]]:
    source = stage_maps()[stage - 1]
    rows = source.splitlines()
    cells = bytearray(GRID * GRID)
    base_x = 12
    base_y = 24
    found_base = False
    for row in range(GRID):
        line = rows[row] if row < len(rows) else ""
        for col in range(GRID):
            tile = MAP_CHARS.get(line[col] if col < len(line) else " ", 0)
            cells[row * GRID + col] = tile
            if tile == BASE:
                if not found_base:
                    base_x, base_y = col, row
                    found_base = True
                else:
                    base_x = min(base_x, col)
                    base_y = min(base_y, row)
    return cells, (base_x, base_y)


def cell_index(col: int, row: int) -> int:
    return row * GRID + col


def tile_at(cells: bytearray, col: int, row: int) -> int:
    if col < 0 or row < 0 or col >= GRID or row >= GRID:
        return STEEL
    return cells[cell_index(col, row)]


def set_tile(cells: bytearray, col: int, row: int, tile: int) -> None:
    if 0 <= col < GRID and 0 <= row < GRID:
        cells[cell_index(col, row)] = tile


def rects_overlap(
    ax: float, ay: float, aw: float, ah: float, bx: float, by: float, bw: float, bh: float
) -> bool:
    return ax < bx + bw and ax + aw > bx and ay < by + bh and ay + ah > by


def pixels_to_cell(value: float) -> int:
    return int(value // CELL)
