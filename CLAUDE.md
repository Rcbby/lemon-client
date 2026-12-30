# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Overview

Lemon Client is a Windows desktop autoclicker ("click booster"): a CustomTkinter GUI and `pynput` global mouse listener in `autoclicker.py`, with the click logic in `click_booster.py` and the hotkey parser in `hotkey.py`. It is packaged as a single exe with PyInstaller.

## Commands

```powershell
pip install -r requirements.txt
python autoclicker.py   # run the app
python build.py         # build dist/LemonClient.exe (run from the repo root)
python -m unittest      # run all tests (no real clicks are sent)
python -m unittest test_click_booster.TriggerTests.test_slow_clicks_do_not_boost   # single test
```

There is no linter config. `test_autoclicker.py` briefly opens the real window, so it needs a desktop session.

## Architecture

`ClickBooster` gets its click function and clock passed in, so tests run it without a real mouse. It has two modes (`MODE_BURST`, `MODE_HOLD`). Several threads use it:

- **Tk main thread**: the switch starts and stops the mouse listener and calls `booster.stop()`; `set_cps()` is the only place that changes the CPS, keeping booster, slider and label in sync; `on_mode()` stops the boost and swaps `booster.mode`. Settings apply from the next click.
- **pynput mouse listener thread**: `on_click` reacts to real presses. In burst mode, 4 presses of the same button within 1 s start a boost that each further fast press extends to 0.1 s past that press; the other button ends it and restarts the count. In hold mode, pressing a button boosts it until it is released.
- **pynput keyboard thread** (`GlobalHotKeys`): the configured hotkey toggles the switch. It fires on pynput's thread, so `_on_hotkey` marshals onto Tk with `self.after(0, ...)`. Tests pass `start_hotkey=False` so no real keyboard hook is installed.
- **Worker thread** (daemon, at most one): sends the extra clicks while a boost is active, averaging `cps` per second with per-gap random jitter (`JITTER`), in both modes.

## Gotchas

- **The listener also receives the booster's own clicks.** `on_click` must keep ignoring events with `injected` set (needs pynput >= 1.8), otherwise a boost retriggers itself and never stops. This matters for hold mode too: the simulated button release must not be read as the user letting go.
- Don't hold the booster's lock while sending a click: Windows may be waiting for the listener thread, which can be waiting for that lock.
- **Icon:** `build.py` bundles `lemon.ico` into the exe, and `resource_path()` in `autoclicker.py` finds it both from source and in the exe. Load any new bundled file the same way and add it to `build.py` with `--add-data`. The exe file itself still has the default PyInstaller icon (no `--icon`).
- `LemonClient.spec` is generated and gitignored. Change build options in `build.py`, not in the spec.
