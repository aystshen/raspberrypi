import unittest

try:
    import pygame

    from battle_city.input import (
        InputController,
        _controller_attached,
        _controller_axis_mode,
        _normalize_axis,
    )
except ImportError:
    pygame = None
    InputController = None


class FakeController:
    def __init__(self, buttons=(), axes=None, joystick=None):
        self.buttons = set(buttons)
        self.axes = axes or {}
        self.joystick = joystick

    def get_button(self, button):
        return button in self.buttons

    def get_axis(self, axis):
        return self.axes.get(axis, 0.0)

    def as_joystick(self):
        if self.joystick is None:
            raise AttributeError("no raw joystick")
        return self.joystick


class FakeJoystick:
    def __init__(self, axes=None, hats=()):
        self.axes = axes or {}
        self.hats = list(hats)

    def get_numaxes(self):
        return max(self.axes, default=-1) + 1

    def get_axis(self, axis):
        return self.axes.get(axis, 0.0)

    def get_numhats(self):
        return len(self.hats)

    def get_hat(self, hat):
        return self.hats[hat]


@unittest.skipIf(InputController is None, "Pygame is not installed")
class InputMappingTests(unittest.TestCase):
    def collect(self, controller, player=0, axis_mode="normalized"):
        input_controller = object.__new__(InputController)
        return input_controller._collect_gamepad(controller, player, axis_mode)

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

    def test_unsigned_eight_bit_axes_use_128_as_center(self):
        neutral = self.collect(
            FakeController(
                axes={
                    pygame.CONTROLLER_AXIS_LEFTX: 128,
                    pygame.CONTROLLER_AXIS_LEFTY: 128,
                }
            ),
            axis_mode="unsigned8",
        )
        left = self.collect(
            FakeController(
                axes={
                    pygame.CONTROLLER_AXIS_LEFTX: 0,
                    pygame.CONTROLLER_AXIS_LEFTY: 128,
                }
            ),
            axis_mode="unsigned8",
        )
        up = self.collect(
            FakeController(
                axes={
                    pygame.CONTROLLER_AXIS_LEFTX: 128,
                    pygame.CONTROLLER_AXIS_LEFTY: 0,
                }
            ),
            axis_mode="unsigned8",
        )
        self.assertFalse(any(action.startswith("p1_") for action in neutral))
        self.assertIn("p1_left", left)
        self.assertIn("p1_up", up)

    def test_controller_attached_supports_method_api(self):
        class Controller:
            def __init__(self, attached):
                self._attached = attached

            def attached(self):
                return self._attached

        self.assertTrue(_controller_attached(Controller(True)))
        self.assertFalse(_controller_attached(Controller(False)))

    def test_axis_mode_detects_eight_bit_controller(self):
        eight_bit = FakeController(
            axes={
                pygame.CONTROLLER_AXIS_LEFTX: 128,
                pygame.CONTROLLER_AXIS_LEFTY: 128,
                pygame.CONTROLLER_AXIS_RIGHTX: 128,
                pygame.CONTROLLER_AXIS_RIGHTY: 128,
            }
        )
        signed = FakeController(
            axes={
                pygame.CONTROLLER_AXIS_LEFTX: 0,
                pygame.CONTROLLER_AXIS_LEFTY: 0,
                pygame.CONTROLLER_AXIS_RIGHTX: 0,
                pygame.CONTROLLER_AXIS_RIGHTY: 0,
            }
        )
        self.assertEqual("unsigned8", _controller_axis_mode(eight_bit))
        self.assertEqual("normalized", _controller_axis_mode(signed))
        self.assertEqual(1.0, _normalize_axis(32767, "normalized"))

    def test_diagonal_stick_selects_only_dominant_axis(self):
        horizontal = self.collect(
            FakeController(
                axes={
                    pygame.CONTROLLER_AXIS_LEFTX: 1.0,
                    pygame.CONTROLLER_AXIS_LEFTY: 0.6,
                }
            )
        )
        vertical = self.collect(
            FakeController(
                axes={
                    pygame.CONTROLLER_AXIS_LEFTX: 0.6,
                    pygame.CONTROLLER_AXIS_LEFTY: 1.0,
                }
            )
        )
        self.assertIn("p1_right", horizontal)
        self.assertNotIn("p1_down", horizontal)
        self.assertIn("p1_down", vertical)
        self.assertNotIn("p1_right", vertical)

    def test_dpad_preempts_conflicting_stick_direction(self):
        actions = self.collect(
            FakeController(
                buttons=(pygame.CONTROLLER_BUTTON_DPAD_RIGHT,),
                axes={pygame.CONTROLLER_AXIS_LEFTX: -1.0},
            )
        )
        self.assertIn("p1_right", actions)
        self.assertNotIn("p1_left", actions)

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

    def test_back_has_dedicated_action(self):
        actions = self.collect(
            FakeController(buttons=(pygame.CONTROLLER_BUTTON_BACK,))
        )
        self.assertIn("back", actions)
        self.assertNotIn("pause", actions)

    def test_triggers_fire(self):
        actions = self.collect(
            FakeController(
                axes={pygame.CONTROLLER_AXIS_TRIGGERRIGHT: 1.0}
            )
        )
        self.assertIn("p1_fire", actions)

    def test_unmapped_left_stick_falls_back_to_raw_axes(self):
        controller = FakeController(
            joystick=FakeJoystick(axes={0: -1.0, 1: 0.0})
        )
        actions = self.collect(controller)
        self.assertIn("p1_left", actions)

    def test_mapped_axis_takes_precedence_over_raw_axis(self):
        controller = FakeController(
            axes={pygame.CONTROLLER_AXIS_LEFTX: 1.0},
            joystick=FakeJoystick(axes={0: -1.0}),
        )
        actions = self.collect(controller)
        self.assertIn("p1_right", actions)
        self.assertNotIn("p1_left", actions)

    def test_unmapped_dpad_falls_back_to_raw_hat(self):
        up = self.collect(FakeController(joystick=FakeJoystick(hats=[(0, 1)])))
        down = self.collect(FakeController(joystick=FakeJoystick(hats=[(0, -1)])))
        self.assertIn("p1_up", up)
        self.assertIn("menu_up", up)
        self.assertIn("p1_down", down)
        self.assertIn("menu_down", down)


if __name__ == "__main__":
    unittest.main()
