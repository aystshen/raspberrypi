"""Pure-Python Battle City rules, independent of the display backend."""

from __future__ import annotations

import json
import math
import os
import random
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterable, Protocol

from .config import (
    BASE,
    BASE_DEAD,
    BONUS_ENEMY_INDEXES,
    BRICK,
    BULLET_SPEED,
    CELL,
    DIRECTIONS,
    DOWN,
    ENEMIES_PER_STAGE,
    ENEMY_SPAWNS,
    ENEMY_TYPES,
    FAST_BULLET_SPEED,
    FIELD,
    FREEZE_TICKS,
    GRID,
    ICE,
    ICE_SLIDE_PIXELS,
    LEFT,
    MAX_ENEMIES_1P,
    MAX_ENEMIES_2P,
    PLAYER_PALETTE,
    PLAYER_POINTS,
    PLAYER_SPAWNS,
    PLAYER_SPEED,
    PLAYER_START_LIVES,
    POWERUP_POINTS,
    POWERUP_SHIELD_TICKS,
    POWERUP_TYPES,
    POWERUP_WEIGHTS,
    RESPAWN_TICKS,
    RIGHT,
    SHOVEL_TICKS,
    SPAWN_SHIELD_TICKS,
    STAGE_COUNT,
    STEEL,
    UP,
    WATER,
    enemy_queue,
    spawn_interval,
    stage_number,
)
from .levels import parse_stage, rects_overlap, set_tile, tile_at

TITLE = "title"
INTRO = "intro"
PLAY = "play"
PAUSE = "pause"
CLEAR = "clear"
GAME_OVER = "game_over"


class AudioLike(Protocol):
    def play(self, name: str) -> None: ...


class NullAudio:
    def play(self, name: str) -> None:
        pass


class HighScoreStore:
    def __init__(self, path: Path | str | None = None) -> None:
        if path is None:
            data_home = Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local" / "share"))
            path = data_home / "battle-city-local" / "highscore.json"
        self.path = Path(path)

    def load(self) -> int:
        try:
            with self.path.open("r", encoding="utf-8") as handle:
                value = int(json.load(handle).get("high_score", 20000))
            return max(0, value)
        except (FileNotFoundError, ValueError, TypeError, OSError, json.JSONDecodeError):
            return 20000

    def save(self, value: int) -> None:
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            temporary = self.path.with_suffix(".tmp")
            with temporary.open("w", encoding="utf-8") as handle:
                json.dump({"high_score": int(value)}, handle)
            temporary.replace(self.path)
        except OSError:
            pass


@dataclass
class InputSnapshot:
    held: dict[str, int] = field(default_factory=dict)
    pressed: set[str] = field(default_factory=set)
    tap_position: tuple[int, int] | None = None

    def is_held(self, action: str) -> bool:
        return action in self.held

    def was_pressed(self, *actions: str) -> bool:
        return any(action in self.pressed for action in actions)

    def direction(self, groups: Iterable[Iterable[str]]) -> int | None:
        result = None
        latest = -1
        for direction, actions in enumerate(groups):
            for action in actions:
                if action not in self.held:
                    continue
                order = self.held[action]
                if order > latest:
                    latest = order
                    result = direction
        return result


@dataclass
class Player:
    kind: str
    id: int
    x: float
    y: float
    dir: int = UP
    active: bool = True
    lives: int = PLAYER_START_LIVES
    tier: int = 0
    shield: int = 0
    respawn: int = 0
    move_acc: float = 0.0
    slide: int = 0
    stun: int = 0
    moving: bool = False


@dataclass
class Enemy:
    kind: str
    id: str
    type: str
    x: float
    y: float
    dir: int = DOWN
    hp: int = 1
    active: bool = True
    dead: bool = False
    entering: bool = True
    bonus: bool = False
    flash: int = 0
    move_acc: float = 0.0
    turn_cooldown: int = 20


@dataclass
class Bullet:
    id: int
    x: float
    y: float
    dir: int
    speed: float
    power: bool
    owner: str
    owner_id: int | str
    dead: bool = False


@dataclass
class Effect:
    kind: str
    x: float
    y: float
    start: int
    duration: int
    size: int = 0
    seed: int = 0
    text: str = ""


@dataclass
class Powerup:
    x: float
    y: float
    type: str


class Game:
    def __init__(
        self,
        audio: AudioLike | None = None,
        high_score_store: HighScoreStore | None = None,
        start_stage: int = 1,
    ) -> None:
        self.audio: AudioLike = audio or NullAudio()
        self.start_stage = stage_number(start_stage)
        self.high_score_store = high_score_store or HighScoreStore()
        self.mode = TITLE
        self.menu_index = 0
        self.high_score = self.high_score_store.load()
        self.run_high_score = self.high_score
        self.tick = 0
        self.player_count = 1
        self.stage = self.start_stage
        self.score = 0
        self.lives = [PLAYER_START_LIVES, PLAYER_START_LIVES]
        self.tiers = [0, 0]
        self.players: list[Player] = []
        self.enemies: list[Enemy] = []
        self.bullets: list[Bullet] = []
        self.effects: list[Effect] = []
        self.powerup: Powerup | None = None
        self.cells = bytearray(GRID * GRID)
        self.base = (12, 24)
        self.base_alive = True
        self.enemy_queue: list[str] = []
        self.kill_counts = {"basic": 0, "fast": 0, "power": 0, "armor": 0}
        self.killed = 0
        self.spawned = 0
        self.spawn_timer = 0
        self.spawn_point = 0
        self.stage_ticks = 0
        self.intro_ticks = 0
        self.clear_ticks = 0
        self.game_over_ticks = 0
        self.game_over_wait_ticks = 120
        self.freeze_ticks = 0
        self.shovel_ticks = 0
        self.shovel_cells: list[tuple[int, int, int]] = []
        self.shovel_map: dict[tuple[int, int], int] = {}
        self.ending: dict | None = None
        self.next_bullet_id = 1

    def start_game(self, player_count: int) -> None:
        self.player_count = player_count
        self.run_high_score = self.high_score
        self.score = 0
        self.lives = [PLAYER_START_LIVES, PLAYER_START_LIVES]
        self.tiers = [0, 0]
        self.stage = self.start_stage
        self.menu_index = 0
        self.begin_stage(self.stage)

    def reset_to_title(self) -> None:
        self.save_high_score()
        self.audio.play("title")
        self.mode = TITLE
        self.menu_index = 0
        self.stage = self.start_stage
        self.score = 0
        self.players = []
        self.enemies = []
        self.bullets = []
        self.effects = []
        self.powerup = None
        self.ending = None
        self.player_count = 1

    def begin_stage(self, stage: int) -> None:
        self.stage = stage_number(stage)
        self.cells, self.base = parse_stage(self.stage)
        self.base_alive = True
        self.enemies = []
        self.bullets = []
        self.effects = []
        self.powerup = None
        self.enemy_queue = enemy_queue(self.stage, self._stage_enemies())
        self.kill_counts = {"basic": 0, "fast": 0, "power": 0, "armor": 0}
        self.killed = 0
        self.spawned = 0
        self.spawn_timer = 0
        self.spawn_point = 0
        self.stage_ticks = 0
        self.intro_ticks = 0
        self.clear_ticks = 0
        self.game_over_ticks = 0
        self.freeze_ticks = 0
        self.shovel_ticks = 0
        self.shovel_cells = []
        self.shovel_map = {}
        self.ending = None
        self.next_bullet_id = 1
        self.players = []
        for player_id in range(self.player_count):
            spawn = PLAYER_SPAWNS[player_id] if player_id < len(PLAYER_SPAWNS) else PLAYER_SPAWNS[0]
            lives = self.lives[player_id]
            active = lives > 0
            self.players.append(
                Player(
                    kind="player",
                    id=player_id,
                    x=spawn[0],
                    y=spawn[1],
                    active=active,
                    lives=lives,
                    tier=self.tiers[player_id],
                    shield=SPAWN_SHIELD_TICKS if active else 0,
                )
            )
            if active:
                self.add_spawn_effect(spawn[0], spawn[1] - 8)
        self.mode = INTRO
        self.audio.play("stageStart")

    @staticmethod
    def _stage_enemies() -> list[list[int]]:
        from .levels import stage_enemies

        return stage_enemies()

    def update(self, input_state: InputSnapshot) -> None:
        if self.mode == TITLE:
            self.tick += 1
            self.update_title(input_state)
        elif self.mode == INTRO:
            self.tick += 1
            self.update_intro()
        elif self.mode == PLAY:
            self.tick += 1
            self.update_play(input_state)
        elif self.mode == PAUSE:
            self.update_pause(input_state)
        elif self.mode == CLEAR:
            self.tick += 1
            self.update_clear()
        elif self.mode == GAME_OVER:
            self.tick += 1
            self.update_game_over(input_state)

    def update_title(self, input_state: InputSnapshot) -> None:
        if input_state.was_pressed("menu_up", "p1_up", "p2_up"):
            self.menu_index = (self.menu_index + 1) % 2
            self.audio.play("menu")
        elif input_state.was_pressed("menu_down", "p1_down", "p2_down"):
            self.menu_index = (self.menu_index + 1) % 2
            self.audio.play("menu")
        if input_state.was_pressed("confirm"):
            self.audio.play("select")
            self.start_game(1 if self.menu_index == 0 else 2)

    def update_intro(self) -> None:
        self.update_effects()
        self.intro_ticks += 1
        if self.intro_ticks >= 120:
            self.mode = PLAY
            self.intro_ticks = 0

    def update_play(self, input_state: InputSnapshot) -> None:
        if self.ending:
            self.ending["timer"] -= 1
            self.update_effects()
            if self.ending["timer"] <= 0:
                self.enter_game_over()
            return
        if input_state.was_pressed("pause"):
            self.mode = PAUSE
            self.audio.play("pause")
            return

        self.stage_ticks += 1
        self.update_timers()
        self.update_players(input_state)
        if self.ending:
            self.update_effects()
            return
        self.update_spawning()
        self.update_enemies()
        self.update_bullets()
        self.update_powerup()
        self.update_effects()

        if not self.base_alive:
            self.begin_ending("base", 100)
        self.check_players_lost()
        if not self.ending and self.killed >= ENEMIES_PER_STAGE:
            self.finish_stage()

    def update_pause(self, input_state: InputSnapshot) -> None:
        if input_state.was_pressed("pause"):
            self.mode = PLAY
            self.audio.play("pause")

    def update_clear(self) -> None:
        self.update_effects()
        self.clear_ticks += 1
        if 20 <= self.clear_ticks < 160 and (self.clear_ticks - 20) % 7 == 0:
            self.audio.play("tallyTick")
        if self.clear_ticks == 162:
            self.audio.play("tallyDone")
        if self.clear_ticks >= 180:
            self.begin_stage(self.stage + 1)

    def update_game_over(self, input_state: InputSnapshot) -> None:
        self.update_effects()
        self.game_over_ticks += 1
        if (
            input_state.was_pressed("confirm")
            or self.game_over_ticks >= self.game_over_wait_ticks
        ):
            self.reset_to_title()

    def update_timers(self) -> None:
        if self.freeze_ticks > 0:
            self.freeze_ticks -= 1
        if self.shovel_ticks > 0:
            self.shovel_ticks -= 1
            if self.shovel_ticks == 0:
                self.restore_shovel_wall()

    def update_players(self, input_state: InputSnapshot) -> None:
        for player in self.players:
            if not player.active:
                if player.respawn > 0:
                    player.respawn -= 1
                    if player.respawn == 0:
                        self.respawn_player(player)
                continue
            if player.shield > 0:
                player.shield -= 1
            if player.stun > 0:
                player.stun -= 1
                player.moving = False
                continue

            direction = input_state.direction(self.player_movement_groups(player.id))
            if direction is not None and direction != player.dir:
                self.set_tank_direction(player, direction)
                player.slide = 0
            if direction is not None:
                player.moving = self.move_tank(player, player.dir, PLAYER_SPEED)
                player.slide = ICE_SLIDE_PIXELS if self.is_on_ice(player) else 0
            elif self.is_on_ice(player) and player.slide > 0:
                player.moving = self.move_tank(player, player.dir, 0.55)
                player.slide = player.slide - 1 if player.moving else 0
            else:
                player.moving = False
                player.move_acc = 0.0
                player.slide = 0

            if input_state.was_pressed(*self.player_fire_actions(player.id)):
                self.fire_player_bullet(player)

    def player_movement_groups(self, player_id: int) -> tuple[tuple[str, ...], ...]:
        if player_id == 0:
            if self.player_count == 1:
                return (
                    ("p1_up", "p2_up"),
                    ("p1_right", "p2_right"),
                    ("p1_down", "p2_down"),
                    ("p1_left", "p2_left"),
                )
            return (("p1_up",), ("p1_right",), ("p1_down",), ("p1_left",))
        return (("p2_up",), ("p2_right",), ("p2_down",), ("p2_left",))

    def player_fire_actions(self, player_id: int) -> tuple[str, ...]:
        if player_id == 0:
            return ("p1_fire", "p2_fire") if self.player_count == 1 else ("p1_fire",)
        return ("p2_fire",)

    def update_spawning(self) -> None:
        if self.freeze_ticks > 0 or self.spawned >= ENEMIES_PER_STAGE:
            return
        max_enemies = MAX_ENEMIES_2P if self.player_count == 2 else MAX_ENEMIES_1P
        if len(self.enemies) >= max_enemies:
            return
        if self.spawn_timer > 0:
            self.spawn_timer -= 1
            return

        spawn_index = -1
        for offset in range(len(ENEMY_SPAWNS)):
            index = (self.spawn_point + offset) % len(ENEMY_SPAWNS)
            spawn = ENEMY_SPAWNS[index]
            if self.spawn_area_clear(spawn[0], 0):
                spawn_index = index
                break
        if spawn_index < 0:
            self.spawn_timer = 20
            return

        spawn = ENEMY_SPAWNS[spawn_index]
        enemy_type = self.enemy_queue[self.spawned] if self.spawned < len(self.enemy_queue) else "basic"
        spec = ENEMY_TYPES[enemy_type]
        self.enemies.append(
            Enemy(
                kind="enemy",
                id=f"e{self.spawned}",
                type=enemy_type,
                x=spawn[0],
                y=spawn[1],
                hp=spec.hp,
                bonus=self.spawned in BONUS_ENEMY_INDEXES,
                turn_cooldown=20 + random.randrange(30),
            )
        )
        self.add_spawn_effect(spawn[0], 0)
        self.audio.play("spawn")
        self.spawned += 1
        self.spawn_point = (spawn_index + 1) % len(ENEMY_SPAWNS)
        self.spawn_timer = spawn_interval(self.stage, self.player_count)

    def spawn_area_clear(self, x: float, y: float) -> bool:
        for player in self.players:
            if player.active and rects_overlap(x, y, 16, 16, player.x, player.y, 16, 16):
                return False
        for enemy in self.enemies:
            if not enemy.dead and rects_overlap(x, y, 16, 16, enemy.x, enemy.y, 16, 16):
                return False
        for row in range(2):
            for col in range(int(x), int(x) + 16, 8):
                if self.is_tank_blocking(tile_at(self.cells, col // 8, row)):
                    return False
        return True

    def update_enemies(self) -> None:
        self.enemies = [enemy for enemy in self.enemies if not enemy.dead]
        for enemy in self.enemies:
            if enemy.flash > 0:
                enemy.flash -= 1
            if self.freeze_ticks > 0:
                continue
            spec = ENEMY_TYPES[enemy.type]
            if enemy.entering:
                self.move_tank(enemy, DOWN, spec.speed)
                if enemy.y >= 0:
                    enemy.entering = False
                continue

            aligned = enemy.x % 8 == 0 and enemy.y % 8 == 0
            if enemy.turn_cooldown > 0:
                enemy.turn_cooldown -= 1
            moved = self.move_tank(enemy, enemy.dir, spec.speed)
            if not moved:
                self.choose_enemy_direction(enemy, True)
                self.move_tank(enemy, enemy.dir, spec.speed)
            elif aligned and enemy.turn_cooldown <= 0 and random.random() < 0.055:
                self.choose_enemy_direction(enemy, False)
            if enemy.turn_cooldown <= 0:
                enemy.turn_cooldown = 24 + random.randrange(34)
            self.try_enemy_shoot(enemy)

    def choose_enemy_direction(self, enemy: Enemy, blocked: bool) -> None:
        valid = [direction for direction in range(4) if self.can_step(enemy, direction)]
        if not valid:
            return
        phase = 0 if self.stage_ticks < 600 else 1 if self.stage_ticks < 1800 else 2
        if phase == 0 and not blocked:
            self.set_tank_direction(enemy, valid[random.randrange(len(valid))])
            enemy.turn_cooldown = 24 + random.randrange(34)
            return

        target = self.base_target() if phase == 2 else (self.nearest_player_target(enemy) or self.base_target())
        scored = []
        for direction in valid:
            vector = DIRECTIONS[direction]
            nx = enemy.x + vector[0] * 12
            ny = enemy.y + vector[1] * 12
            distance = abs(nx + 8 - target[0]) + abs(ny + 8 - target[1])
            reverse_penalty = 18 if direction == (enemy.dir + 2) % 4 else 0
            continue_bonus = -8 if direction == enemy.dir else 0
            scored.append((distance + reverse_penalty + continue_bonus, direction))
        scored.sort(key=lambda item: item[0])
        choice = scored[0][1]
        if not blocked and len(scored) > 1 and random.random() < 0.18:
            choice = scored[1][1]
        self.set_tank_direction(enemy, choice)
        enemy.turn_cooldown = 24 + random.randrange(34)

    def try_enemy_shoot(self, enemy: Enemy) -> None:
        if self.freeze_ticks > 0:
            return
        if any(
            bullet.owner == "enemy" and bullet.owner_id == enemy.id and not bullet.dead
            for bullet in self.bullets
        ):
            return
        target = self.nearest_player_target(enemy) or self.base_target()
        center_x = enemy.x + 8
        center_y = enemy.y + 8
        aligned_x = abs(center_x - target[0]) < 12
        aligned_y = abs(center_y - target[1]) < 12
        facing = (
            (enemy.dir == UP and target[1] < center_y)
            or (enemy.dir == DOWN and target[1] > center_y)
            or (enemy.dir == LEFT and target[0] < center_x)
            or (enemy.dir == RIGHT and target[0] > center_x)
        )
        chance = 0.065 if (aligned_x or aligned_y) and facing else 0.022
        if random.random() < chance:
            self.fire_enemy_bullet(enemy)

    def nearest_player_target(self, enemy: Enemy) -> tuple[float, float] | None:
        nearest = None
        best_distance = math.inf
        for player in self.players:
            if not player.active:
                continue
            distance = abs(player.x - enemy.x) + abs(player.y - enemy.y)
            if distance < best_distance:
                best_distance = distance
                nearest = player
        return (nearest.x + 8, nearest.y + 8) if nearest else None

    def base_target(self) -> tuple[float, float]:
        return (self.base[0] * 8 + 8, self.base[1] * 8 - 4)

    def update_bullets(self) -> None:
        for bullet in self.bullets:
            if bullet.dead:
                continue
            remaining = bullet.speed
            while remaining > 0 and not bullet.dead:
                step = min(2.0, remaining)
                vector = DIRECTIONS[bullet.dir]
                bullet.x += vector[0] * step
                bullet.y += vector[1] * step
                remaining -= step
                self.collide_bullet_world(bullet)
            if not bullet.dead:
                self.collide_bullet_tanks(bullet)
        self.collide_bullet_pairs()
        self.bullets = [bullet for bullet in self.bullets if not bullet.dead]
        self.enemies = [enemy for enemy in self.enemies if not enemy.dead]

    def collide_bullet_world(self, bullet: Bullet) -> None:
        if bullet.x < -4 or bullet.y < -4 or bullet.x > FIELD + 4 or bullet.y > FIELD + 4:
            bullet.dead = True
            return
        center_x = bullet.x + 2
        center_y = bullet.y + 2
        col = int(center_x // CELL)
        row = int(center_y // CELL)
        tile = tile_at(self.cells, col, row)
        if tile == BASE:
            bullet.dead = True
            self.destroy_base()
            return
        if tile == BRICK:
            self.destroy_brick_area(bullet, col, row)
            bullet.dead = True
            self.add_spark(center_x, center_y)
            self.audio.play("brick")
            return
        if tile == STEEL:
            if bullet.power and bullet.owner == "player":
                set_tile(self.cells, col, row, 0)
            bullet.dead = True
            self.add_spark(center_x, center_y)
            self.audio.play("steel")

    def destroy_brick_area(self, bullet: Bullet, col: int, row: int) -> None:
        vertical = bullet.dir in (UP, DOWN)
        center_x = bullet.x + 2
        center_y = bullet.y + 2
        if vertical:
            other = col - 1 if center_x % 8 < 4 else col + 1
            for target_col in (col, other):
                if tile_at(self.cells, target_col, row) == BRICK:
                    set_tile(self.cells, target_col, row, 0)
        else:
            other = row - 1 if center_y % 8 < 4 else row + 1
            for target_row in (row, other):
                if tile_at(self.cells, col, target_row) == BRICK:
                    set_tile(self.cells, col, target_row, 0)

    def collide_bullet_tanks(self, bullet: Bullet) -> None:
        if bullet.owner == "player":
            for enemy in self.enemies:
                if enemy.dead:
                    continue
                if rects_overlap(bullet.x, bullet.y, 4, 4, enemy.x, enemy.y, 16, 16):
                    bullet.dead = True
                    self.damage_enemy(enemy, bullet)
                    return
            for player in self.players:
                if player.id == bullet.owner_id or not player.active:
                    continue
                if rects_overlap(bullet.x, bullet.y, 4, 4, player.x, player.y, 16, 16):
                    bullet.dead = True
                    if player.shield <= 0:
                        player.stun = 50
                    self.add_spark(bullet.x + 2, bullet.y + 2)
                    self.audio.play("steel")
                    return
        else:
            for player in self.players:
                if not player.active:
                    continue
                if rects_overlap(bullet.x, bullet.y, 4, 4, player.x, player.y, 16, 16):
                    bullet.dead = True
                    if player.shield > 0:
                        self.add_spark(bullet.x + 2, bullet.y + 2)
                        self.audio.play("steel")
                    else:
                        self.destroy_player(player)
                    return

    def collide_bullet_pairs(self) -> None:
        for index, first in enumerate(self.bullets):
            if first.dead:
                continue
            for second in self.bullets[index + 1 :]:
                if second.dead or first.owner == second.owner:
                    continue
                if abs(first.x - second.x) < 6 and abs(first.y - second.y) < 6:
                    first.dead = True
                    second.dead = True
                    self.add_spark((first.x + second.x) / 2 + 2, (first.y + second.y) / 2 + 2)
                    break

    def fire_player_bullet(self, player: Player) -> None:
        speed = FAST_BULLET_SPEED if player.tier >= 1 else BULLET_SPEED
        self.add_bullet(player, "player", player.id, speed, player.tier >= 3)
        self.audio.play("shoot")

    def fire_enemy_bullet(self, enemy: Enemy) -> None:
        spec = ENEMY_TYPES[enemy.type]
        self.add_bullet(
            enemy,
            "enemy",
            enemy.id,
            FAST_BULLET_SPEED if spec.fast_bullet else BULLET_SPEED,
            False,
        )
        self.audio.play("enemyShoot")

    def add_bullet(
        self,
        tank: Player | Enemy,
        owner: str,
        owner_id: int | str,
        speed: float,
        power: bool,
    ) -> None:
        vector = DIRECTIONS[tank.dir]
        self.bullets.append(
            Bullet(
                id=self.next_bullet_id,
                x=tank.x + 8 + vector[0] * 8 - 2,
                y=tank.y + 8 + vector[1] * 8 - 2,
                dir=tank.dir,
                speed=speed,
                power=power,
                owner=owner,
                owner_id=owner_id,
            )
        )
        self.next_bullet_id += 1

    def damage_enemy(self, enemy: Enemy, bullet: Bullet) -> None:
        if enemy.dead:
            return
        if enemy.hp > 1:
            enemy.hp -= 1
            enemy.flash = 12
            self.add_spark(bullet.x + 2, bullet.y + 2)
            self.audio.play("enemyHit")
            return
        self.kill_enemy(enemy, bullet, True)

    def kill_enemy(self, enemy: Enemy, source: Player | Bullet | None, drop_powerup: bool) -> None:
        if enemy.dead:
            return
        enemy.dead = True
        spec = ENEMY_TYPES[enemy.type]
        self.killed += 1
        self.kill_counts[enemy.type] += 1
        self.add_score(spec.score)
        self.add_explosion(enemy.x - 8, enemy.y - 8, 32)
        if source is not None:
            self.add_score_popup(str(spec.score), enemy.x + 8, enemy.y)
        if enemy.bonus and drop_powerup:
            self.spawn_powerup()
        self.audio.play("entityKill")

    def destroy_player(self, player: Player) -> None:
        if not player.active:
            return
        player.active = False
        player.moving = False
        player.move_acc = 0.0
        player.slide = 0
        player.shield = 0
        player.stun = 0
        player.lives = max(0, player.lives - 1)
        player.tier = 0
        self.lives[player.id] = player.lives
        self.tiers[player.id] = 0
        player.respawn = RESPAWN_TICKS if player.lives > 0 else 0
        self.add_explosion(player.x - 8, player.y - 8, 32)
        self.audio.play("entityKill")
        self.check_players_lost()

    def respawn_player(self, player: Player) -> None:
        spawn = PLAYER_SPAWNS[player.id]
        player.x, player.y = spawn
        player.dir = UP
        player.active = True
        player.shield = SPAWN_SHIELD_TICKS
        player.respawn = 0
        player.move_acc = 0.0
        player.slide = 0
        player.stun = 0
        self.add_spawn_effect(spawn[0], spawn[1] - 8)
        self.audio.play("spawn")

    def check_players_lost(self) -> None:
        if self.ending:
            return
        lost = all(
            player.lives <= 0 and not player.active and player.respawn <= 0
            for player in self.players
        )
        if lost and self.players:
            self.begin_ending("players", 120)

    def begin_ending(self, reason: str, timer: int) -> None:
        if self.ending:
            return
        self.ending = {"reason": reason, "timer": timer}

    def enter_game_over(self) -> None:
        self.mode = GAME_OVER
        self.ending = None
        self.game_over_ticks = 0
        new_record = self.score > self.run_high_score
        self.save_high_score()
        self.game_over_wait_ticks = 480 if new_record else 120
        self.audio.play("highScore" if new_record else "gameOver")

    def finish_stage(self) -> None:
        self.mode = CLEAR
        self.clear_ticks = 0
        self.save_high_score()
        self.audio.play("victory" if self.stage >= STAGE_COUNT else "stageClear")

    def destroy_base(self) -> None:
        if not self.base_alive:
            return
        self.base_alive = False
        for index, tile in enumerate(self.cells):
            if tile == BASE:
                self.cells[index] = BASE_DEAD
        self.add_explosion(self.base[0] * 8 - 8, self.base[1] * 8 - 8, 32)
        self.audio.play("eagleHit")
        self.begin_ending("base", 100)

    def update_powerup(self) -> None:
        if not self.powerup:
            return
        for player in self.players:
            if not player.active:
                continue
            if rects_overlap(
                self.powerup.x,
                self.powerup.y,
                16,
                16,
                player.x,
                player.y,
                16,
                16,
            ):
                powerup = self.powerup
                self.powerup = None
                self.collect_powerup(player, powerup)
                return

    def spawn_powerup(self) -> None:
        positions = []
        for y in (48, 96, 144, 192):
            for x in (48, 96, 144, 192):
                if self.powerup_area_clear(x, y):
                    positions.append((x, y))
        if not positions:
            for y in range(16, 185, 8):
                for x in range(16, 185, 8):
                    if self.powerup_area_clear(x, y):
                        positions.append((x, y))
        position = random.choice(positions) if positions else (48, 48)
        roll = random.random() * 8
        powerup_type = POWERUP_TYPES[-1]
        for index, weight in enumerate(POWERUP_WEIGHTS):
            roll -= weight
            if roll < 0:
                powerup_type = POWERUP_TYPES[index]
                break
        self.powerup = Powerup(position[0], position[1], powerup_type)
        self.audio.play("powerupAppear")

    def powerup_area_clear(self, x: float, y: float) -> bool:
        if rects_overlap(x, y, 16, 16, self.base[0] * 8, self.base[1] * 8, 16, 16):
            return False
        for row in range(int(y), int(y) + 16, 8):
            for col in range(int(x), int(x) + 16, 8):
                if self.is_tank_blocking(tile_at(self.cells, col // 8, row // 8)):
                    return False
        return True

    def collect_powerup(self, player: Player, powerup: Powerup) -> None:
        self.add_score(POWERUP_POINTS)
        self.add_score_popup(str(POWERUP_POINTS), powerup.x + 8, powerup.y)
        self.audio.play("powerup")
        if powerup.type == "star":
            if player.tier < 3:
                player.tier += 1
                self.tiers[player.id] = player.tier
            else:
                self.add_score(1000)
        elif powerup.type == "helmet":
            player.shield = max(player.shield, POWERUP_SHIELD_TICKS)
        elif powerup.type == "clock":
            self.freeze_ticks = FREEZE_TICKS
        elif powerup.type == "shovel":
            self.activate_shovel()
        elif powerup.type == "grenade":
            for enemy in list(self.enemies):
                self.kill_enemy(enemy, player, False)
        elif powerup.type == "tank":
            player.lives += 1
            self.lives[player.id] = player.lives
            self.audio.play("life1" if player.id == 0 else "life2")

    def activate_shovel(self) -> None:
        if not self.base_alive:
            return
        self.shovel_ticks = SHOVEL_TICKS
        for row in range(self.base[1] - 1, self.base[1] + 2):
            for col in range(self.base[0] - 1, self.base[0] + 3):
                tile = tile_at(self.cells, col, row)
                if tile not in (BRICK, STEEL):
                    continue
                key = (col, row)
                if key not in self.shovel_map:
                    self.shovel_cells.append((col, row, tile))
                    self.shovel_map[key] = tile
                set_tile(self.cells, col, row, STEEL)

    def restore_shovel_wall(self) -> None:
        for col, row, tile in self.shovel_cells:
            set_tile(self.cells, col, row, tile)
        self.shovel_cells = []
        self.shovel_map = {}

    def update_effects(self) -> None:
        self.effects = [
            effect for effect in self.effects if self.tick - effect.start < effect.duration
        ]

    def add_explosion(self, x: float, y: float, size: int) -> None:
        self.effects.append(
            Effect(
                "explosion",
                x,
                y,
                self.tick,
                36,
                size=size,
                seed=random.randrange(997),
            )
        )

    def add_spark(self, x: float, y: float) -> None:
        self.effects.append(
            Effect("spark", x, y, self.tick, 12, seed=random.randrange(97))
        )

    def add_spawn_effect(self, x: float, y: float) -> None:
        self.effects.append(Effect("spawn", x, y, self.tick, 48))

    def add_score_popup(self, text: str, x: float, y: float) -> None:
        self.effects.append(Effect("text", x, y, self.tick, 60, text=text))

    def add_score(self, points: int) -> None:
        self.score += points
        if self.score > self.high_score:
            self.high_score = self.score
            self.high_score_store.save(self.high_score)

    def save_high_score(self) -> None:
        if self.score > self.high_score:
            self.high_score = self.score
        self.high_score_store.save(max(self.high_score, self.score))

    def move_tank(self, tank: Player | Enemy, direction: int, speed: float) -> bool:
        tank.move_acc = (tank.move_acc or 0.0) + speed
        moved = False
        while tank.move_acc >= 1:
            tank.move_acc -= 1
            if not self.try_step(tank, direction):
                tank.move_acc = 0
                return moved
            moved = True
            if isinstance(tank, Enemy) and tank.entering and tank.y >= 0:
                tank.entering = False
        return moved

    def try_step(self, tank: Player | Enemy, direction: int) -> bool:
        vector = DIRECTIONS[direction]
        nx = tank.x + vector[0]
        ny = tank.y + vector[1]
        if self.is_blocked_at(tank, nx, ny):
            return False
        tank.x = nx
        tank.y = ny
        return True

    def is_blocked_at(self, tank: Player | Enemy, x: float, y: float) -> bool:
        if x < 0 or x > FIELD - 16 or y > FIELD - 16:
            return True
        if y < 0:
            return not (
                isinstance(tank, Enemy) and tank.entering and y >= -16
            )
        left = int((x + 1) // CELL)
        right = int((x + 14) // CELL)
        top = int((y + 1) // CELL)
        bottom = int((y + 14) // CELL)
        for row in range(top, bottom + 1):
            for col in range(left, right + 1):
                if self.is_tank_blocking(tile_at(self.cells, col, row)):
                    return True
        return self.tank_collision_at(tank, x, y)

    def tank_collision_at(self, tank: Player | Enemy, x: float, y: float) -> bool:
        for other in self.players:
            if other is tank or not other.active:
                continue
            if rects_overlap(x, y, 16, 16, other.x, other.y, 16, 16):
                return True
        for other in self.enemies:
            if other is tank or other.dead:
                continue
            if rects_overlap(x, y, 16, 16, other.x, other.y, 16, 16):
                return True
        return False

    def can_step(self, tank: Player | Enemy, direction: int) -> bool:
        vector = DIRECTIONS[direction]
        return not self.is_blocked_at(tank, tank.x + vector[0], tank.y + vector[1])

    def set_tank_direction(self, tank: Player | Enemy, direction: int) -> None:
        if tank.dir == direction:
            return
        if DIRECTIONS[direction][0] != 0:
            snapped_y = round(tank.y / CELL) * CELL
            if not self.is_blocked_at(tank, tank.x, snapped_y):
                tank.y = snapped_y
        else:
            snapped_x = round(tank.x / CELL) * CELL
            if not self.is_blocked_at(tank, snapped_x, tank.y):
                tank.x = snapped_x
        tank.dir = direction
        tank.move_acc = 0.0

    def is_on_ice(self, tank: Player | Enemy) -> bool:
        col = int((tank.x + 8) // CELL)
        row = int((tank.y + 8) // CELL)
        return tile_at(self.cells, col, row) == ICE

    @staticmethod
    def is_tank_blocking(tile: int) -> bool:
        return tile in (BRICK, STEEL, WATER, BASE, BASE_DEAD)

    def score_text(self) -> str:
        return f"{max(0, self.score):06d}"

    def high_score_text(self) -> str:
        return f"{max(0, self.high_score):06d}"

    def stage_text(self) -> str:
        return f"{self.stage:02d}"

    def palette(self, tank: Player | Enemy) -> dict:
        if isinstance(tank, Player):
            return PLAYER_PALETTE
        spec = ENEMY_TYPES[tank.type]
        return {"body": spec.body, "light": spec.light, "dark": spec.dark, "tread": (50, 50, 48)}
