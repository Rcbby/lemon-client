import ctypes
import threading
import time
import unittest

from pynput.mouse import Button, Listener

from click_booster import BOOST_DURATION, MODE_HOLD, ClickBooster

LEFT, RIGHT = Button.left, Button.right


def press(booster, button=LEFT, times=1, injected=False):
    for _ in range(times):
        booster.on_click(0, 0, button, True, injected)
        booster.on_click(0, 0, button, False, injected)


def down(booster, button=LEFT, injected=False):
    booster.on_click(0, 0, button, True, injected)


def up(booster, button=LEFT, injected=False):
    booster.on_click(0, 0, button, False, injected)


class TriggerTests(unittest.TestCase):
    """When a boost starts and ends, on a fake clock."""

    def setUp(self):
        self.now = 100.0
        self.booster = ClickBooster(lambda button: None, clock=lambda: self.now)
        self.addCleanup(self.booster.stop)

    def press_every(self, gap, times, button=LEFT):
        for i in range(times):
            if i:
                self.now += gap
            press(self.booster, button)

    def test_three_clicks_do_not_boost(self):
        self.press_every(0.1, 3)
        self.assertIsNone(self.booster.active_button())

    def test_four_fast_clicks_boost_the_clicked_button(self):
        for button in (LEFT, RIGHT):
            with self.subTest(button=button):
                self.press_every(0.1, 4, button)
                self.assertEqual(self.booster.active_button(), button)

    def test_slow_clicks_do_not_boost(self):
        self.press_every(0.4, 10)
        self.assertIsNone(self.booster.active_button())

    def test_boost_ends_after_last_real_click(self):
        self.press_every(0.1, 4)
        self.now += BOOST_DURATION
        self.assertIsNone(self.booster.active_button())

    def test_continued_clicking_extends_boost(self):
        self.press_every(0.09, 20)
        self.assertEqual(self.booster.active_button(), LEFT)

    def test_simulated_clicks_neither_start_nor_extend_boost(self):
        press(self.booster, times=10, injected=True)
        self.assertIsNone(self.booster.active_button())
        self.press_every(0.1, 4)
        self.now += BOOST_DURATION / 2
        press(self.booster, times=10, injected=True)
        self.now += BOOST_DURATION / 2
        self.assertIsNone(self.booster.active_button())

    def test_switching_button_ends_boost_at_once(self):
        self.press_every(0.1, 4, LEFT)
        press(self.booster, RIGHT)
        self.assertIsNone(self.booster.active_button())

    def test_new_button_needs_its_own_clicks(self):
        self.press_every(0.1, 4, LEFT)
        self.press_every(0.1, 3, RIGHT)
        self.assertIsNone(self.booster.active_button())
        self.press_every(0.1, 1, RIGHT)
        self.assertEqual(self.booster.active_button(), RIGHT)

    def test_alternating_buttons_do_not_boost(self):
        for button in (LEFT, RIGHT) * 5:
            press(self.booster, button)
        self.assertIsNone(self.booster.active_button())

    def test_other_buttons_are_ignored(self):
        press(self.booster, Button.middle, times=10)
        self.assertIsNone(self.booster.active_button())

    def test_stop_ends_boost_and_forgets_clicks(self):
        self.press_every(0.1, 4)
        self.booster.stop()
        self.assertIsNone(self.booster.active_button())
        self.press_every(0.1, 3)
        self.assertIsNone(self.booster.active_button())


class HoldModeTests(unittest.TestCase):
    """Hold mode starting and stopping, on a fake clock."""

    def setUp(self):
        self.now = 100.0
        self.booster = ClickBooster(lambda button: None, mode=MODE_HOLD, clock=lambda: self.now)
        self.addCleanup(self.booster.stop)

    def test_single_press_boosts_at_once(self):
        for button in (LEFT, RIGHT):
            with self.subTest(button=button):
                down(self.booster, button)
                self.assertEqual(self.booster.active_button(), button)
                up(self.booster, button)

    def test_release_stops_boost(self):
        down(self.booster, LEFT)
        up(self.booster, LEFT)
        self.assertIsNone(self.booster.active_button())

    def test_boost_does_not_expire_while_held(self):
        down(self.booster, LEFT)
        self.now += 100.0
        self.assertEqual(self.booster.active_button(), LEFT)

    def test_injected_press_does_not_boost(self):
        down(self.booster, LEFT, injected=True)
        self.assertIsNone(self.booster.active_button())

    def test_injected_release_does_not_stop(self):
        # The booster's own simulated release must not end a real hold
        down(self.booster, LEFT)
        up(self.booster, LEFT, injected=True)
        self.assertEqual(self.booster.active_button(), LEFT)

    def test_release_of_other_button_does_not_stop(self):
        down(self.booster, LEFT)
        up(self.booster, RIGHT)
        self.assertEqual(self.booster.active_button(), LEFT)

    def test_pressing_other_button_switches_boost(self):
        down(self.booster, LEFT)
        down(self.booster, RIGHT)
        self.assertEqual(self.booster.active_button(), RIGHT)

    def test_middle_button_is_ignored(self):
        down(self.booster, Button.middle)
        self.assertIsNone(self.booster.active_button())

    def test_stop_ends_hold(self):
        down(self.booster, LEFT)
        self.booster.stop()
        self.assertIsNone(self.booster.active_button())


class WorkerTests(unittest.TestCase):
    """The extra clicks themselves, on the real clock with a fake mouse."""

    def setUp(self):
        self.clicks = []
        self.first_click = threading.Event()
        self.booster = ClickBooster(self.fake_click, cps=50)
        self.addCleanup(self.booster.stop)

    def fake_click(self, button):
        self.clicks.append(button)
        # Like the OS, report the simulated click back to the listener
        press(self.booster, button, injected=True)
        self.first_click.set()

    def boost(self, button):
        self.first_click.clear()
        press(self.booster, button, times=4)
        self.assertTrue(self.first_click.wait(2))

    def assert_no_more_clicks(self):
        count = len(self.clicks)
        time.sleep(0.3)
        self.assertEqual(len(self.clicks), count)

    def test_clicking_stops_when_user_stops(self):
        self.boost(LEFT)
        time.sleep(BOOST_DURATION + 0.1)
        self.assert_no_more_clicks()

    def test_no_old_button_clicks_after_switch(self):
        self.boost(LEFT)
        press(self.booster, RIGHT)
        time.sleep(0.03)  # a click already under way may still finish
        self.clicks.clear()
        self.boost(RIGHT)
        time.sleep(BOOST_DURATION)
        self.assertEqual(set(self.clicks), {RIGHT})

    def test_stop_halts_clicking(self):
        self.boost(LEFT)
        self.booster.stop()
        time.sleep(0.03)
        self.assert_no_more_clicks()

    def test_click_rate_matches_cps(self):
        for cps in (20, 50, 100):
            with self.subTest(cps=cps):
                self.booster.cps = cps
                self.clicks.clear()
                end = time.monotonic() + 1.5
                while time.monotonic() < end:
                    press(self.booster, times=4)
                    time.sleep(0.02)
                self.booster.stop()
                self.assertAlmostEqual(len(self.clicks) / 1.5, cps, delta=cps * 0.1)
                time.sleep(0.1)  # let the worker finish

    def test_can_boost_again_after_finishing(self):
        self.boost(LEFT)
        time.sleep(BOOST_DURATION + 0.1)
        self.boost(LEFT)


class HoldWorkerTests(unittest.TestCase):
    """Hold mode's extra clicks, on the real clock with a fake mouse."""

    def setUp(self):
        self.clicks = []
        self.first_click = threading.Event()
        self.booster = ClickBooster(self.fake_click, cps=50, mode=MODE_HOLD)
        self.addCleanup(self.booster.stop)

    def fake_click(self, button):
        self.clicks.append((button, time.monotonic()))
        up(self.booster, button, injected=True)  # the OS reports our click back
        self.first_click.set()

    def test_holding_clicks_then_release_stops(self):
        down(self.booster, LEFT)
        self.assertTrue(self.first_click.wait(2))
        time.sleep(0.2)
        up(self.booster, LEFT)
        time.sleep(0.03)  # a click already under way may still finish
        count = len(self.clicks)
        self.assertGreater(count, 3)  # kept clicking while held
        time.sleep(0.3)
        self.assertEqual(len(self.clicks), count)  # nothing after release

    def test_rate_is_near_cps_but_jittered(self):
        self.booster.cps = 30
        down(self.booster, LEFT)
        self.assertTrue(self.first_click.wait(2))
        time.sleep(1.0)
        up(self.booster, LEFT)
        times = [t for _, t in self.clicks]
        self.assertAlmostEqual(len(times), 30, delta=6)  # ~24-36 in a second
        gaps = [b - a for a, b in zip(times, times[1:])]
        self.assertGreater(len(set(round(g, 4) for g in gaps)), 1)  # not perfectly even


class ListenerTests(unittest.TestCase):
    def test_pynput_reports_simulated_clicks_as_injected(self):
        # Feeds pynput the Windows hook data directly, so nothing is really clicked
        seen = []
        listener = Listener(on_click=lambda x, y, button, pressed, injected: seen.append(injected))
        for flags in (0, Listener._MSLLHOOKSTRUCT.LLMHF_INJECTED):
            data = Listener._MSLLHOOKSTRUCT(flags=flags)
            listener._handle_message(0, Listener.WM_LBUTTONDOWN, ctypes.addressof(data))
        self.assertEqual(seen, [False, True])


if __name__ == "__main__":
    unittest.main()
