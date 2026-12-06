import unittest

try:
    import pygame

    from battle_city.input import InputController
except ImportError:
    pygame = None
    InputController = None


class FakeController:
    def __init__(self, buttons=(), axes=None):
        self.buttons = set(buttons)
        self.axes = axes or {}

    def get_button(self, button):
        return button in self.buttons

    def get_axis(self, axis):
        return self.axes.get(axis, 0.0)


@unittest.skipIf(InputController is None, "Pygame is not installed")
class InputMappingTests(unittest.TestCase):
    def collect(self, controller, player=0):
        input_controller = object.__new__(InputController)
        return input_controller._collect_gamepad(controller, player)

    def test_left_stick_and_dpad_directions(self):
        left = self.collect(
            FakeController(axes={pygame.CONTROLLER_AXIS_LEFTX: -1.0})
        )
        up = self.collect(
            FakeController(axes={pygame.CONTROLLER_AXIS_LEFTY: -1.0})
        )
        right = self.collect(
            FakeController(buttons=(pygame.CONTROLLER_BUTTON_DPAD_RIGHT,))
        )
        self.assertIn("p1_left", left)
        self.assertIn("p1_up", up)
        self.assertIn("menu_up", up)
        self.assertIn("p1_right", right)

    def test_face_button_fires_and_confirms_for_player_one(self):
        actions = self.collect(
            FakeController(buttons=(pygame.CONTROLLER_BUTTON_A,))
        )
        self.assertIn("p1_fire", actions)
        self.assertIn("confirm", actions)

    def test_second_player_fires_and_confirms(self):
        actions = self.collect(
            FakeController(buttons=(pygame.CONTROLLER_BUTTON_A,)), player=1
        )
        self.assertIn("p2_fire", actions)
        self.assertIn("confirm", actions)

    def test_start_pauses(self):
        actions = self.collect(
            FakeController(buttons=(pygame.CONTROLLER_BUTTON_START,))
        )
        self.assertIn("pause", actions)

    def test_triggers_fire(self):
        actions = self.collect(
            FakeController(
                axes={pygame.CONTROLLER_AXIS_TRIGGERRIGHT: 1.0}
            )
        )
        self.assertIn("p1_fire", actions)


if __name__ == "__main__":
    unittest.main()
