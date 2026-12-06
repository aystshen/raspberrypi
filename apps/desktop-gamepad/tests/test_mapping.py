import tempfile
import unittest
from pathlib import Path

from desktop_gamepad import (
    button_action,
    controller_attached,
    detect_axis_mode,
    game_is_running,
    movement_vector,
    normalize_axis,
)


class MappingTests(unittest.TestCase):
    def test_controller_attached_supports_method_api(self):
        class Controller:
            def __init__(self, attached):
                self._attached = attached

            def attached(self):
                return self._attached

        self.assertFalse(controller_attached(None))
        self.assertTrue(controller_attached(Controller(True)))
        self.assertFalse(controller_attached(Controller(False)))

    def test_unsigned_eight_bit_axis_uses_128_as_center(self):
        self.assertEqual("unsigned8", detect_axis_mode((128, 128, 128, 128)))
        self.assertEqual(0.0, normalize_axis(128, "unsigned8"))
        self.assertAlmostEqual(1.0, normalize_axis(255, "unsigned8"))
        self.assertAlmostEqual(1.0, normalize_axis(32767, "unsigned8"))
        self.assertAlmostEqual(-1.0, normalize_axis(-32768, "unsigned8"))
        self.assertLess(normalize_axis(899, "unsigned8"), 0.05)
        self.assertAlmostEqual(-1.0, normalize_axis(0, "unsigned8"))

    def test_normalized_axis_preserves_float_range(self):
        self.assertEqual("normalized", detect_axis_mode((0.1, -0.2, 0.0, 0.0)))
        self.assertAlmostEqual(0.5, normalize_axis(0.5, "normalized"))

    def test_center_deadzone_stops_pointer(self):
        self.assertEqual((0.0, 0.0), movement_vector(0.1, -0.1, 0, 0))

    def test_analog_direction_keeps_partial_speed(self):
        x_axis, y_axis = movement_vector(1.0, 0.0, 0, 0)
        self.assertAlmostEqual(1.0, x_axis)
        self.assertAlmostEqual(0.0, y_axis)

    def test_dpad_diagonal_is_normalized(self):
        x_axis, y_axis = movement_vector(0.0, 0.0, 1, 1)
        self.assertAlmostEqual(2**-0.5, x_axis)
        self.assertAlmostEqual(2**-0.5, y_axis)

    def test_button_actions_cover_desktop_controls(self):
        self.assertEqual(("click", "left"), button_action("a"))
        self.assertEqual(("click", "right"), button_action("b"))
        self.assertEqual(("key", "Return"), button_action("x"))
        self.assertEqual(("key", "Escape"), button_action("y"))
        self.assertEqual(("key", "Escape"), button_action("back"))
        self.assertEqual(("key", "Super_L"), button_action("start"))
        self.assertEqual(("scroll", "-3", "0"), button_action("leftshoulder"))
        self.assertEqual(("scroll", "3", "0"), button_action("rightshoulder"))
        self.assertIsNone(button_action("dpad_up"))

    def test_battle_city_process_marker_is_detected(self):
        with tempfile.TemporaryDirectory() as temporary:
            proc_root = Path(temporary)
            process = proc_root / "123"
            process.mkdir()
            (process / "cmdline").write_bytes(
                b"/usr/bin/python3\0-m\0battle_city.main\0"
            )
            self.assertTrue(game_is_running(proc_root))
            self.assertFalse(game_is_running(proc_root / "missing"))


if __name__ == "__main__":
    unittest.main()
