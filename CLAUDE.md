# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Overview

Lemon Client is a Windows desktop autoclicker ("click booster"): a CustomTkinter GUI and `pynput` global mouse listener in `lemon_client/app.py`, with the click logic in `click_booster.py`, the global hotkey in `hotkey.py`, saved settings in `settings.py` and all direct Windows API calls in `windows.py` (all in the `lemon_client` package; `main.py` only starts it). It is packaged as a single exe with PyInstaller.

## Commands

```powershell
pip install -r requirements.txt
python main.py          # run the app
python build.py         # build dist/LemonClient.exe (run from the repo root)
python -m unittest      # run all tests (no real clicks are sent)
python -m unittest tests.test_click_booster.TriggerTests.test_slow_clicks_do_not_boost   # single test
```

There is no linter config. `tests/test_app.py` briefly opens the real window, so it needs a desktop session.

## Architecture

`ClickBooster` gets its click function and clock passed in, so tests run it without a real mouse. It has two modes (`MODE_BURST`, `MODE_HOLD`). Several threads use it:

- **Tk main thread**: the switch starts and stops the mouse listener and calls `booster.stop()`; `set_cps()` is the only place that changes the CPS, keeping booster, slider and label in sync; `set_mode()` stops the boost and swaps `booster.mode`. Both apply from the next click and are saved shortly after (`save_soon()`). Every 100 ms `stop_if_input_blocked()` ends a boost if the PC is locked or an admin prompt is open, because Windows then hides the button release.
- **pynput mouse listener thread**: `on_click` reacts to real presses. In burst mode, 4 presses of the same button within 1 s start a boost that each further fast press extends to 0.1 s past that press; the other button ends it and restarts the count. In hold mode, a button held longer than `HOLD_DELAY` is boosted until it is released; the delay keeps normal clicks single.
- **pynput keyboard thread** (`HotkeyListener`): one hook both captures a new hotkey (click the button, press a key) and toggles the switch. Its callbacks run inside the hook, so they only put work in `hotkey_events`, which the Tk thread polls. Calling Tk there, even `after()`, can block the hook and make Windows drop key events. Keys are matched by virtual-key code, not character. Tests pass `start_hotkey=False` so no real keyboard hook is installed.
- **Worker thread** (daemon, at most one): sends the extra clicks while a boost is active, at `cps` on average in burst mode. In hold mode the rate also drifts on purpose (`HOLD_RATE`, 18-21 at 20 CPS).

## Gotchas

- **The listener also receives the booster's own clicks.** `on_click` must keep ignoring events with `injected` set (needs pynput >= 1.8), otherwise a boost retriggers itself and never stops. This matters for hold mode too: the simulated button release must not be read as the user letting go.
- The window is always excluded from screen capture (`hide_from_capture`), so screenshots of it come out empty. For a new `docs/screenshot.png`, call `SetWindowDisplayAffinity(app.hwnd, 0)` on a running instance first.
- `LemonClient()` without a `settings_path` neither loads nor saves settings. Tests rely on this to leave the user's own file alone.
- Only one copy can run (`claim_single_instance`); a second start brings the open window to the front.
- `on_mouse` skips presses on the app's own window. Without that, hold mode auto-clicks the on/off switch.
- Don't hold the booster's lock while sending a click: Windows may be waiting for the listener thread, which can be waiting for that lock.
- **Icon:** `build.py` bundles `assets/lemon.ico` into the exe, and `resource_path()` in `app.py` finds it both from source and in the exe. Load any new bundled file the same way and add it to `build.py` with `--add-data`.
- The version is `__version__` in `lemon_client/__init__.py`.
- Bundled libraries and their licences are listed in `THIRD_PARTY_NOTICES.md`. Update it and `licenses/` when dependencies change.
- `LemonClient.spec` is generated and gitignored. Change build options in `build.py`, not in the spec.
