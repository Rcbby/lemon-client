import ctypes
import os
import tempfile
import threading
import uuid
import unittest
from ctypes import wintypes
from unittest import mock

from pynput.keyboard import Key
from pynput.mouse import Button

from lemon_client import windows
from lemon_client.click_booster import HOLD_DELAY, MODE_BURST, MODE_HOLD
from lemon_client.app import DEFAULT_CPS, MAX_CPS, MIN_CPS, LemonClient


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
        for mode in (MODE_HOLD, MODE_BURST):
            self.app.mode_buttons[mode].invoke()
            self.assertEqual(self.app.booster.mode, mode)


class HotkeyControlTests(GuiTestCase):
    def press(self, key):
        self.app.hotkeys.press(key)
        self.app.hotkeys.release(key)
        self.app.handle_hotkey_events()

    def label(self):
        return self.app.hotkey_button.cget("text")

    def test_click_then_press_selects_the_key(self):
        self.assertEqual(self.label(), "F6")
        self.app.hotkey_button.invoke()
        self.assertEqual(self.label(), "Press a key…")
        self.press(Key.f7)
        self.assertEqual(self.label(), "F7")

    def test_esc_or_second_click_keeps_the_old_key(self):
        self.app.hotkey_button.invoke()
        self.press(Key.esc)
        self.assertEqual(self.label(), "F6")
        self.app.hotkey_button.invoke()
        self.app.hotkey_button.invoke()
        self.press(Key.f7)
        self.assertEqual(self.label(), "F6")


    def test_keyboard_hook_never_waits_for_the_window(self):
        # The Tk thread is busy here (it runs this test), so a waiting callback would hang
        hook = threading.Thread(target=self.app.hotkeys.press, args=(Key.f6,), daemon=True)
        hook.start()
        hook.join(1)
        self.assertFalse(hook.is_alive())


class OwnWindowTests(GuiTestCase):
    def test_presses_on_the_app_are_not_boosted(self):
        self.app.set_mode(MODE_HOLD)
        now = 0.0
        self.app.booster._clock = lambda: now
        self.app.booster._ensure_worker = lambda: None  # never send real clicks
        for own, expected in ((True, None), (False, Button.left)):
            self.app.is_own_window = lambda x, y: own
            self.app.on_mouse(0, 0, Button.left, True, False)
            now += HOLD_DELAY
            self.assertEqual(self.app.booster.active_button(), expected)
        self.app.is_own_window = lambda x, y: True
        self.app.on_mouse(0, 0, Button.left, False, False)
        self.assertIsNone(self.app.booster.active_button())

    def test_recognises_its_own_window(self):
        self.app.attributes("-topmost", True)
        self.app.update()
        x, y = self.app.winfo_rootx() + 40, self.app.winfo_rooty() + 40
        self.assertTrue(self.app.is_own_window(x, y))
        self.assertFalse(self.app.is_own_window(x - 10000, y))


class WindowsTests(GuiTestCase):
    def test_window_is_hidden_from_screen_sharing(self):
        value = wintypes.DWORD()
        windows.user32.GetWindowDisplayAffinity(wintypes.HWND(self.app.hwnd), ctypes.byref(value))
        self.assertEqual(value.value, windows.WDA_EXCLUDEFROMCAPTURE)

    def test_blocked_input_ends_a_hold(self):
        self.app.set_mode(MODE_HOLD)
        self.app.booster._ensure_worker = lambda: None  # never send real clicks
        self.app.listener = mock.Mock()
        self.app.booster.on_click(0, 0, Button.left, True, False)
        for blocked, expected in ((False, Button.left), (True, None)):
            with mock.patch("lemon_client.windows.input_blocked", return_value=blocked):
                self.app.stop_if_input_blocked()
            self.assertEqual(self.app.booster._active_button(), expected)

    def test_only_one_copy_can_run(self):
        name = f"LemonClientTest-{uuid.uuid4()}"
        first = windows.claim_single_instance(name)
        self.assertTrue(first)
        self.assertIsNone(windows.claim_single_instance(name))
        windows.kernel32.CloseHandle(first)


class SavedSettingsTests(unittest.TestCase):
    def test_choices_survive_a_restart(self):
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "LemonClient", "settings.json")
            app = LemonClient(settings_path=path, start_hotkey=False)
            app.set_cps(33)
            app.set_mode(MODE_HOLD)
            app.hotkeys.capture()
            app.hotkeys.press(Key.f7)
            app.on_close()

            app = LemonClient(settings_path=path, start_hotkey=False)
            self.addCleanup(app.destroy)
            self.assertEqual((app.booster.cps, app.booster.mode), (33, MODE_HOLD))
            self.assertEqual(app.cps_label.cget("text"), "33")
            self.assertEqual(app.hotkey_button.cget("text"), "F7")


if __name__ == "__main__":
    unittest.main()
