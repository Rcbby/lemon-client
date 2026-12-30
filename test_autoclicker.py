import unittest

from autoclicker import DEFAULT_CPS, MAX_CPS, MIN_CPS, LemonClient


class CpsControlTests(unittest.TestCase):
    """Opens the window briefly; the mouse listener and real clicks are never used."""

    def setUp(self):
        self.app = LemonClient()
        self.addCleanup(self.app.destroy)
        self.app.update()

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


if __name__ == "__main__":
    unittest.main()
