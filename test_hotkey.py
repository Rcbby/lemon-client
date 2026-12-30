import unittest

import hotkey


class ParseTests(unittest.TestCase):
    def test_function_key(self):
        self.assertEqual(hotkey.parse("F6"), ([], "f6"))
        self.assertEqual(hotkey.to_pynput("F6"), "<f6>")
        self.assertEqual(hotkey.display("f6"), "F6")

    def test_single_letter(self):
        self.assertEqual(hotkey.to_pynput("k"), "k")
        self.assertEqual(hotkey.display("k"), "K")

    def test_modifiers_combo(self):
        self.assertEqual(hotkey.to_pynput("ctrl+shift+k"), "<ctrl>+<shift>+k")
        self.assertEqual(hotkey.display("ctrl+shift+k"), "Ctrl+Shift+K")

    def test_modifier_order_is_normalised(self):
        # Order and aliases don't matter; output is canonical
        self.assertEqual(hotkey.to_pynput("shift+control+K"), "<ctrl>+<shift>+k")
        self.assertEqual(hotkey.to_pynput("win+a"), "<cmd>+a")

    def test_named_key_with_modifier(self):
        self.assertEqual(hotkey.to_pynput("alt+space"), "<alt>+<space>")
        self.assertEqual(hotkey.display("alt+space"), "Alt+Space")

    def test_duplicate_modifier_collapses(self):
        self.assertEqual(hotkey.to_pynput("ctrl+ctrl+j"), "<ctrl>+j")

    def test_whitespace_is_tolerated(self):
        self.assertEqual(hotkey.to_pynput("  ctrl +  j "), "<ctrl>+j")

    def test_invalid_hotkeys(self):
        for bad in ["", "   ", "ctrl", "shift+alt", "ctrl+a+b", "f99", "ctrl+", "++", "status"]:
            with self.subTest(bad=bad):
                self.assertFalse(hotkey.is_valid(bad))
                with self.assertRaises(ValueError):
                    hotkey.parse(bad)


if __name__ == "__main__":
    unittest.main()
