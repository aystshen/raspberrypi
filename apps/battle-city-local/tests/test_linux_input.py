import unittest

from battle_city.linux_input import LINUX_KEY_ACTIONS


class LinuxKeyboardMappingTests(unittest.TestCase):
    def test_player_one_movement_and_fire(self):
        self.assertIn("p1_up", LINUX_KEY_ACTIONS[103])
        self.assertIn("p1_left", LINUX_KEY_ACTIONS[105])
        self.assertIn("p1_right", LINUX_KEY_ACTIONS[106])
        self.assertIn("p1_fire", LINUX_KEY_ACTIONS[57])
        self.assertIn("p1_fire", LINUX_KEY_ACTIONS[36])

    def test_player_two_and_control_keys(self):
        self.assertIn("p2_up", LINUX_KEY_ACTIONS[17])
        self.assertIn("p2_fire", LINUX_KEY_ACTIONS[33])
        self.assertIn("confirm", LINUX_KEY_ACTIONS[28])
        self.assertIn("pause", LINUX_KEY_ACTIONS[1])
        self.assertIn("pause", LINUX_KEY_ACTIONS[25])
        self.assertIn("quit", LINUX_KEY_ACTIONS[68])


if __name__ == "__main__":
    unittest.main()
