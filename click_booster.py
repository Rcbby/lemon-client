import random
import threading
import time
from collections import deque

from pynput.mouse import Button

TRIGGER_CLICKS = 4      # this many real clicks ...
TRIGGER_WINDOW = 1.0    # ... within this many seconds start a burst boost
BOOST_DURATION = 0.1    # seconds a burst boost outlives the last real click
JITTER = 0.1            # each gap varies by up to this fraction; the average stays at cps
BOOST_BUTTONS = (Button.left, Button.right)

MODE_BURST = "burst"    # 4 fast clicks start a boost that trails off when you stop
MODE_HOLD = "hold"      # hold the button down and it keeps clicking until you release
MODES = (MODE_BURST, MODE_HOLD)


class ClickBooster:
    """Adds extra clicks while the user is clicking.

    Two modes:
      - burst: TRIGGER_CLICKS fast presses of a button start a boost that lasts
        BOOST_DURATION past the last real press.
      - hold: holding a button down boosts it until it is released.

    In both modes the extra clicks come at `cps` per second on average, with each
    gap randomised by +/-JITTER so the timing isn't perfectly even.

    Only real clicks count: simulated ones, including the booster's own, are
    ignored, otherwise a boost would keep itself alive after the user stops.
    `click` is called with the button for every extra click.
    """

    def __init__(self, click, cps=20, mode=MODE_BURST, clock=time.monotonic):
        self.cps = cps
        self.mode = mode
        self._click = click
        self._clock = clock
        self._changed = threading.Condition()  # guards everything below
        self._presses = deque(maxlen=TRIGGER_CLICKS)
        self._last_button = None
        self._boost_button = None
        self._boost_until = 0.0
        self._worker_running = False

    def on_click(self, x, y, button, pressed, injected):
        """pynput listener callback."""
        if injected or button not in BOOST_BUTTONS:
            return
        with self._changed:
            if self.mode == MODE_HOLD:
                self._handle_hold(button, pressed)
            elif pressed:
                self._handle_burst(button)

    def stop(self):
        """End any boost immediately and forget previous clicks."""
        with self._changed:
            self._reset()

    def active_button(self):
        """Return the button being boosted right now, or None."""
        with self._changed:
            return self._active_button()

    def _handle_burst(self, button):
        now = self._clock()
        if button != self._last_button:
            # Switching buttons ends the old boost; the new button must earn its own
            self._reset()
            self._last_button = button
        self._presses.append(now)
        if (len(self._presses) == TRIGGER_CLICKS
                and now - self._presses[0] <= TRIGGER_WINDOW):
            self._boost_button = button
            self._boost_until = now + BOOST_DURATION
            self._ensure_worker()

    def _handle_hold(self, button, pressed):
        if pressed:
            # Press boosts this button until it is released; no time limit
            self._boost_button = button
            self._boost_until = float("inf")
            self._ensure_worker()
        elif button == self._boost_button:
            # Releasing the held button ends the boost
            self._boost_button = None
            self._boost_until = 0.0
            self._changed.notify_all()

    def _reset(self):
        self._presses.clear()
        self._last_button = None
        self._boost_button = None
        self._boost_until = 0.0
        self._changed.notify_all()

    def _ensure_worker(self):
        if not self._worker_running:
            self._worker_running = True
            threading.Thread(target=self._run, daemon=True).start()

    def _active_button(self):
        return self._boost_button if self._clock() < self._boost_until else None

    def _run(self):
        next_click = self._clock()
        try:
            while True:
                with self._changed:
                    button = self._active_button()
                    if button is None:
                        # Cleared under the lock so a new click can't miss the ending worker
                        self._worker_running = False
                        return
                # Click without the lock: the OS may wait for the listener thread meanwhile
                self._click(button)
                # Schedule from the planned time, not from now, so late wake-ups don't lower the rate
                next_click += random.uniform(1 - JITTER, 1 + JITTER) / self.cps
                delay = max(0, next_click - self._clock())
                with self._changed:
                    # Wakes early when the boost is stopped or the button changes
                    self._changed.wait_for(lambda: self._boost_button != button, timeout=delay)
        except BaseException:
            with self._changed:
                self._worker_running = False
            raise
