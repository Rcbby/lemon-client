import unittest

from pynput.keyboard import Key, KeyCode

from lemon_client.hotkey import Hotkey, HotkeyListener

K = KeyCode.from_vk(0x4B)


class HotkeyTests(unittest.TestCase):
    """Feeds keys in directly; no keyboard hook is installed."""

    def setUp(self):
        self.triggers = 0
        self.captured = []
        self.released_unseen = set()
        self.keys = HotkeyListener(self.count, self.captured.append,
                                   is_down=lambda vk: vk not in self.released_unseen)

    def count(self):
        self.triggers += 1

    def tap(self, *keys):
        for key in keys:
            self.keys.press(key)
        for key in reversed(keys):
            self.keys.release(key)

    def capture(self, *keys):
        self.keys.capture()
        self.tap(*keys)
        return self.keys.hotkey.label

    def test_default_f6_triggers(self):
        self.tap(Key.f6)
        self.tap(Key.f7)
        self.assertEqual(self.triggers, 1)

    def test_pressed_key_becomes_the_hotkey(self):
        self.assertEqual(self.capture(Key.f7), "F7")
        self.assertEqual(self.triggers, 0)  # choosing it must not toggle
        self.tap(Key.f6)
        self.assertEqual(self.triggers, 0)
        self.tap(Key.f7)
        self.assertEqual(self.triggers, 1)

    def test_combination(self):
        self.assertEqual(self.capture(Key.shift, Key.ctrl_l, K), "Ctrl + Shift + K")
        self.tap(K)
        self.tap(Key.ctrl_l, K)
        self.assertEqual(self.triggers, 0)
        self.tap(Key.ctrl_r, Key.shift_r, K)  # right-hand modifiers count too
        self.assertEqual(self.triggers, 1)

    def test_control_character_does_not_matter(self):
        self.capture(Key.ctrl_l, KeyCode(vk=0x4B, char="\x0b"))
        self.tap(Key.ctrl_l, KeyCode(vk=0x4B, char="k"))
        self.assertEqual(self.triggers, 1)

    def test_modifier_alone_keeps_waiting(self):
        self.keys.capture()
        self.tap(Key.shift)
        self.assertTrue(self.keys.capturing)
        self.assertEqual(self.captured, [])

    def test_esc_cancels_and_keeps_hotkey(self):
        self.assertEqual(self.capture(Key.esc), "F6")
        self.assertEqual(self.captured, [None])
        self.assertFalse(self.keys.capturing)

    def test_holding_the_key_triggers_once(self):
        for _ in range(5):
            self.keys.press(Key.f6)
        self.assertEqual(self.triggers, 1)

    def test_key_still_held_after_capture_does_not_trigger(self):
        self.keys.capture()
        for _ in range(5):
            self.keys.press(Key.f7)
        self.assertEqual(self.triggers, 0)

    def test_extra_modifier_still_triggers(self):
        self.tap(Key.shift, Key.f6)
        self.assertEqual(self.triggers, 1)

    def test_release_missed_on_lock_screen_is_forgotten(self):
        for key in (Key.cmd, Key.f6):
            self.keys.press(key)
            self.released_unseen.add(key.value.vk)
        self.assertEqual(self.triggers, 1)
        self.tap(Key.f6)
        self.assertEqual(self.triggers, 2)
        self.assertEqual(self.capture(Key.f7), "F7")

    def test_labels(self):
        for vk, label in ((0x31, "1"), (0x61, "Num 1"), (0x22, "Page Down")):
            self.assertEqual(Hotkey(vk).label, label)


if __name__ == "__main__":
    unittest.main()
