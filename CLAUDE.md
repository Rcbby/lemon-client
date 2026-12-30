# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Overview

Lemon Client is a Windows desktop autoclicker ("click booster"): a CustomTkinter GUI and `pynput` global mouse listener in `autoclicker.py`, with the click logic in `click_booster.py`. It is packaged as a single exe with PyInstaller.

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

`ClickBooster` gets its click function and clock passed in, so tests run it without a real mouse. Three threads use it:

- **Tk main thread**: the switch starts and stops the listener and calls `booster.stop()`; `set_cps()` is the only place that changes the CPS, keeping booster, slider and label in sync. It applies from the next click.
- **pynput listener thread**: `on_click` counts real presses. 4 presses of the same button within 1 s start a boost, and each further fast press extends it to 0.1 s after that press. Pressing the other button ends the boost and restarts the count.
- **Worker thread** (daemon, at most one): sends the extra clicks while a boost is active, averaging `cps` per second with slight random variation.

## Gotchas

- **The listener also receives the booster's own clicks.** `on_click` must keep ignoring events with `injected` set (needs pynput >= 1.8), otherwise a boost retriggers itself and never stops.
- Don't hold the booster's lock while sending a click: Windows may be waiting for the listener thread, which can be waiting for that lock.
- **Icon:** `build.py` bundles `lemon.ico` into the exe, and `resource_path()` in `autoclicker.py` finds it both from source and in the exe. Load any new bundled file the same way and add it to `build.py` with `--add-data`. The exe file itself still has the default PyInstaller icon (no `--icon`).
- `LemonClient.spec` is generated and gitignored. Change build options in `build.py`, not in the spec.
