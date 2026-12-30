import unittest

from click_booster import MODE_BURST, MODE_HOLD
from autoclicker import DEFAULT_CPS, MAX_CPS, MIN_CPS, LemonClient


class GuiTestCase(unittest.TestCase):
    """Opens the real window briefly. The mouse listener, global keyboard hook
    and real clicks are never started (start_hotkey=False)."""

    def setUp(self):
        self.app = LemonClient(start_hotkey=False)
        self.addCleanup(self.app.destroy)
        self.app.update()


class CpsControlTests(GuiTestCase):
    def assert_cps(self, expected):
        self.assertEqual(self.app.booster.cps, expected)
        self.assertEqual(self.app.slider.get(), expected)
        self.assertEqual(self.app.cps_label.cget("text"), str(expected))

    def test_slider_starts_at_default(self):
        self.assert_cps(DEFAULT_CPS)

    def test_every_whole_number_can_be_set(self):
        for cps in range(MIN_CPS, MAX_CPS + 1):
            self.app.set_cps(cps)
            self.assert_cps(cps)

    def test_step_buttons_change_by_one_and_stay_in_range(self):
        self.app.plus.invoke()
        self.assert_cps(DEFAULT_CPS + 1)
        self.app.minus.invoke()
        self.assert_cps(DEFAULT_CPS)
        self.app.set_cps(MAX_CPS)
        self.app.plus.invoke()
        self.assert_cps(MAX_CPS)
        self.app.set_cps(MIN_CPS)
        self.app.minus.invoke()
        self.assert_cps(MIN_CPS)


class ModeControlTests(GuiTestCase):
    def test_starts_in_burst_mode(self):
        self.assertEqual(self.app.booster.mode, MODE_BURST)

    def test_switching_mode_updates_booster(self):
        self.app.on_mode("Hold")
        self.assertEqual(self.app.booster.mode, MODE_HOLD)
        self.app.on_mode("Burst")
        self.assertEqual(self.app.booster.mode, MODE_BURST)


class HotkeyControlTests(GuiTestCase):
    def set_hotkey(self, text):
        self.app.hotkey_entry.delete(0, "end")
        self.app.hotkey_entry.insert(0, text)
        self.app.on_hotkey_change()

    def test_default_hotkey_is_f6(self):
        self.assertEqual(self.app.hotkey, "F6")

    def test_valid_hotkey_is_accepted(self):
        self.set_hotkey("ctrl+shift+k")
        self.assertEqual(self.app.hotkey, "ctrl+shift+k")

    def test_invalid_hotkey_is_rejected_and_keeps_previous(self):
        self.set_hotkey("ctrl+shift+k")
        self.set_hotkey("ctrl+")  # invalid
        self.assertEqual(self.app.hotkey, "ctrl+shift+k")


if __name__ == "__main__":
    unittest.main()
