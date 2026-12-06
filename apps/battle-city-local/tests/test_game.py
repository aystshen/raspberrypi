from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from battle_city.config import (
    BRICK,
    BASE,
    ENEMIES_PER_STAGE,
    GRID,
    STEEL,
    stage_number,
)
from battle_city.game import (
    Bullet,
    Enemy,
    Game,
    HighScoreStore,
    InputSnapshot,
    PLAY,
    Powerup,
)
from battle_city.levels import parse_stage, set_tile, stage_enemies, stage_maps, tile_at


class GameTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.store = HighScoreStore(Path(self.temp_dir.name) / "score.json")

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    def game(self, stage: int = 1, players: int = 1) -> Game:
        game = Game(high_score_store=self.store, start_stage=stage)
        game.start_game(players)
        return game

    def test_all_stages_are_valid_and_keep_enemy_complement(self) -> None:
        maps = stage_maps()
        enemies = stage_enemies()
        self.assertEqual(35, len(maps))
        self.assertEqual(35, len(enemies))
        for index, source in enumerate(maps, start=1):
            rows = source.splitlines()
            self.assertEqual(GRID, len(rows), f"stage {index}")
            self.assertTrue(all(len(row) == GRID for row in rows), f"stage {index}")
            self.assertEqual(ENEMIES_PER_STAGE, sum(enemies[index - 1]))
            cells, base = parse_stage(index)
            self.assertTrue(any(tile == BASE for tile in cells))
            self.assertGreater(base[0], 0)

    def test_start_game_initializes_players_and_intro(self) -> None:
        game = self.game(players=2)
        self.assertEqual(2, len(game.players))
        self.assertEqual([3, 3], [player.lives for player in game.players])
        self.assertEqual("intro", game.mode)

    def test_intro_transitions_to_play_and_spawns_enemy(self) -> None:
        game = self.game()
        for _ in range(121):
            game.update(InputSnapshot())
        self.assertEqual(PLAY, game.mode)
        for _ in range(4):
            game.update(InputSnapshot())
        self.assertEqual(1, game.spawned)
        self.assertEqual(1, len(game.enemies))

    def test_shell_destroys_brick_cells_and_power_breaks_steel(self) -> None:
        game = self.game()
        game.cells = bytearray(GRID * GRID)
        set_tile(game.cells, 5, 4, BRICK)
        set_tile(game.cells, 5, 5, BRICK)
        bullet = Bullet(1, 40, 40, 1, 2, False, "player", 0)
        game.collide_bullet_world(bullet)
        self.assertTrue(bullet.dead)
        self.assertEqual(0, tile_at(game.cells, 5, 4))
        self.assertEqual(0, tile_at(game.cells, 5, 5))

        set_tile(game.cells, 7, 5, STEEL)
        steel_bullet = Bullet(2, 56, 40, 1, 2, True, "player", 0)
        game.collide_bullet_world(steel_bullet)
        self.assertEqual(0, tile_at(game.cells, 7, 5))

    def test_eagle_destruction_starts_ending(self) -> None:
        game = self.game()
        game.destroy_base()
        self.assertFalse(game.base_alive)
        self.assertEqual("base", game.ending["reason"])
        self.assertFalse(any(tile == BASE for tile in game.cells))

    def test_star_upgrades_player_and_armor_absorbs_hits(self) -> None:
        game = self.game()
        player = game.players[0]
        game.collect_powerup(player, Powerup(0, 0, "star"))
        self.assertEqual(1, player.tier)
        enemy = Enemy(kind="enemy", id="e0", type="armor", x=96, y=0, hp=4)
        game.enemies = [enemy]
        bullet = Bullet(3, enemy.x, enemy.y, 1, 2, False, "player", 0)
        for _ in range(3):
            game.damage_enemy(enemy, bullet)
        self.assertEqual(1, enemy.hp)
        game.damage_enemy(enemy, bullet)
        self.assertTrue(enemy.dead)

    def test_shovel_wraps_base_and_restores_on_expiry(self) -> None:
        game = self.game()
        before = {
            (col, row): tile_at(game.cells, col, row)
            for row in range(game.base[1] - 1, game.base[1] + 2)
            for col in range(game.base[0] - 1, game.base[0] + 3)
        }
        game.activate_shovel()
        self.assertTrue(game.shovel_cells)
        for col, row in game.shovel_map:
            self.assertEqual(STEEL, tile_at(game.cells, col, row))
        game.shovel_ticks = 1
        game.update_timers()
        for (col, row), tile in before.items():
            self.assertEqual(tile, tile_at(game.cells, col, row))

    def test_latest_direction_wins(self) -> None:
        snapshot = InputSnapshot(held={"p1_up": 1, "p2_right": 2})
        game = self.game()
        self.assertEqual(1, snapshot.direction(game.player_movement_groups(0)))

    def test_stage_number_wraps(self) -> None:
        self.assertEqual(1, stage_number(36))
        self.assertEqual(35, stage_number(0))


if __name__ == "__main__":
    unittest.main()
