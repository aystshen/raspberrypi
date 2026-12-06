import unittest

from battle_city.touch_input import (
    DRAG_THRESHOLD,
    FIELD_RECT,
    TouchGesture,
    contains,
)


class TouchGestureTests(unittest.TestCase):
    def test_tap_returns_release_position(self):
        touch = TouchGesture()
        touch.down(100, 120, 1.0)
        self.assertEqual((101, 122), touch.up(101, 122, 1.2))

    def test_drag_selects_dominant_direction(self):
        touch = TouchGesture()
        touch.down(100, 100, 0.0)
        touch.move(100 + DRAG_THRESHOLD + 8, 104)
        self.assertEqual("right", touch.direction())
        touch.move(104, 100 - DRAG_THRESHOLD - 8)
        self.assertEqual("up", touch.direction())
        self.assertIsNone(touch.up(104, 80, 0.3))

    def test_stationary_long_press_is_not_a_tap(self):
        touch = TouchGesture()
        touch.down(200, 160, 1.0)
        self.assertIsNone(touch.up(200, 160, 1.6))

    def test_cancel_removes_direction(self):
        touch = TouchGesture()
        touch.down(100, 100, 0.0)
        touch.move(160, 100)
        touch.cancel()
        self.assertIsNone(touch.direction())

    def test_field_hit_box_includes_display_scaling(self):
        self.assertTrue(contains(FIELD_RECT, (8, 4)))
        self.assertTrue(contains(FIELD_RECT, (319, 315)))
        self.assertFalse(contains(FIELD_RECT, (4, 160)))


if __name__ == "__main__":
    unittest.main()
