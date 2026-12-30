import json
import os
import tempfile
import unittest

from lemon_client import settings
from lemon_client.click_booster import MODE_HOLD
from lemon_client.hotkey import Hotkey
from lemon_client.settings import Settings


class SettingsTests(unittest.TestCase):
    """Uses a temporary folder, never the user's own settings."""

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = os.path.join(folder.name, "sub", "settings.json")

    def load_text(self, text):
        os.makedirs(os.path.dirname(self.path), exist_ok=True)
        with open(self.path, "w", encoding="utf-8") as file:
            file.write(text)
        return settings.load(self.path)

    def test_missing_file_gives_defaults(self):
        self.assertEqual(settings.load(self.path), Settings())

    def test_saved_settings_load_again(self):
        chosen = Settings(35, MODE_HOLD, Hotkey(0x4B, frozenset({"ctrl", "shift"})))
        settings.save(self.path, chosen)
        self.assertEqual(settings.load(self.path), chosen)

    def test_broken_files_give_defaults(self):
        for text in ("", "{", "[]", "null", "5", '{"hotkey": []}'):
            with self.subTest(text=text):
                self.assertEqual(self.load_text(text), Settings())

    def test_invalid_values_fall_back_one_by_one(self):
        for cps in (0, 101, "20", True, None, 5.5):
            with self.subTest(cps=cps):
                loaded = self.load_text(json.dumps({"cps": cps, "mode": MODE_HOLD}))
                self.assertEqual(loaded, Settings(mode=MODE_HOLD))
        for hotkey in ({"key": 0, "modifiers": []}, {"key": 75}, {"key": 75, "modifiers": ["x"]},
                       {"key": 75, "modifiers": [[]]}, {"key": "F6", "modifiers": []}):
            with self.subTest(hotkey=hotkey):
                loaded = self.load_text(json.dumps({"cps": 7, "mode": [], "hotkey": hotkey}))
                self.assertEqual(loaded, Settings(cps=7))

    def test_unwritable_location_is_ignored(self):
        blocker = os.path.join(os.path.dirname(os.path.dirname(self.path)), "sub")
        open(blocker, "w").close()  # a file where the folder should be
        settings.save(self.path, Settings())


if __name__ == "__main__":
    unittest.main()
