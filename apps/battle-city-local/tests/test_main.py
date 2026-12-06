from __future__ import annotations

import unittest

try:
    import pygame  # noqa: F401

    from battle_city.game import GAME_OVER, InputSnapshot, PAUSE, PLAY, TITLE
    from battle_city.main import (
        handle_back_button,
        handle_touch_tap,
        merge_pending_presses,
    )
    from battle_city.touch_input import EXIT_RECT, FIELD_RECT, PAUSE_RECT
except ImportError:
    handle_back_button = None
    handle_touch_tap = None
    merge_pending_presses = None


class GameStub:
    def __init__(self, mode: str) -> None:
        self.mode = mode
        self.menu_index = 0


@unittest.skipIf(handle_back_button is None, "Pygame is not installed")
class BackButtonTests(unittest.TestCase):
    def test_first_back_press_requests_pause_during_play(self):
        snapshot = InputSnapshot(pressed={"back"})
        self.assertFalse(handle_back_button(GameStub(PLAY), snapshot))
        self.assertIn("pause", snapshot.pressed)

    def test_second_back_press_requests_exit_while_paused(self):
        snapshot = InputSnapshot(pressed={"back"})
        self.assertTrue(handle_back_button(GameStub(PAUSE), snapshot))

    def test_back_exits_on_title(self):
        snapshot = InputSnapshot(pressed={"back"})
        self.assertTrue(handle_back_button(GameStub(TITLE), snapshot))


@unittest.skipIf(handle_touch_tap is None, "Pygame is not installed")
class TouchTapTests(unittest.TestCase):
    @staticmethod
    def center(rect):
        return (rect[0] + rect[2] // 2, rect[1] + rect[3] // 2)

    def test_field_tap_fires(self):
        snapshot = InputSnapshot(tap_position=self.center(FIELD_RECT))
        self.assertFalse(handle_touch_tap(GameStub(PLAY), snapshot))
        self.assertIn("p1_fire", snapshot.pressed)

    def test_hud_button_pauses(self):
        snapshot = InputSnapshot(tap_position=self.center(PAUSE_RECT))
        self.assertFalse(handle_touch_tap(GameStub(PLAY), snapshot))
        self.assertIn("pause", snapshot.pressed)
        self.assertNotIn("p1_fire", snapshot.pressed)

    def test_pause_overlay_resumes_or_exits(self):
        resume = InputSnapshot(tap_position=(240, 170))
        self.assertFalse(handle_touch_tap(GameStub(PAUSE), resume))
        self.assertIn("pause", resume.pressed)

        exit_snapshot = InputSnapshot(tap_position=self.center(EXIT_RECT))
        self.assertTrue(handle_touch_tap(GameStub(PAUSE), exit_snapshot))

    def test_title_rows_select_players_and_start(self):
        one_player = InputSnapshot(tap_position=(240, 182))
        game = GameStub(TITLE)
        self.assertFalse(handle_touch_tap(game, one_player))
        self.assertEqual(0, game.menu_index)
        self.assertIn("confirm", one_player.pressed)

        two_players = InputSnapshot(tap_position=(240, 210))
        game = GameStub(TITLE)
        self.assertFalse(handle_touch_tap(game, two_players))
        self.assertEqual(1, game.menu_index)
        self.assertIn("confirm", two_players.pressed)

    def test_game_over_tap_returns_to_title(self):
        snapshot = InputSnapshot(tap_position=(240, 238))
        self.assertFalse(handle_touch_tap(GameStub(GAME_OVER), snapshot))
        self.assertIn("confirm", snapshot.pressed)


@unittest.skipIf(merge_pending_presses is None, "Pygame is not installed")
class PendingPressTests(unittest.TestCase):
    def test_press_survives_until_a_game_step_consumes_it(self):
        pending = set()
        first = merge_pending_presses(
            pending, InputSnapshot(held={"p1_fire": 1}, pressed={"p1_fire"})
        )
        self.assertIn("p1_fire", first.pressed)

        second = merge_pending_presses(pending, InputSnapshot(held={"p1_fire": 1}))
        self.assertIn("p1_fire", second.pressed)

        pending.clear()
        third = merge_pending_presses(pending, InputSnapshot(held={"p1_fire": 1}))
        self.assertNotIn("p1_fire", third.pressed)


if __name__ == "__main__":
    unittest.main()
