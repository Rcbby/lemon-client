"""Loads and saves the user's settings as JSON."""
import json
import os
from dataclasses import dataclass

from .click_booster import MODE_BURST, MODES
from .hotkey import DEFAULT_HOTKEY, MODIFIER_LABELS, Hotkey

SETTINGS_PATH = os.path.join(os.environ.get("APPDATA", os.path.expanduser("~")),
                             "LemonClient", "settings.json")
MIN_CPS, MAX_CPS, DEFAULT_CPS = 1, 100, 20


@dataclass(frozen=True)
class Settings:
    cps: int = DEFAULT_CPS
    mode: str = MODE_BURST
    hotkey: Hotkey = DEFAULT_HOTKEY


def load(path):
    """Read settings; anything missing or invalid falls back to its default."""
    try:
        with open(path, encoding="utf-8") as file:
            data = json.load(file)
    except (OSError, ValueError):
        return Settings()
    if not isinstance(data, dict):
        return Settings()
    cps, mode = data.get("cps"), data.get("mode")
    return Settings(
        cps=cps if type(cps) is int and MIN_CPS <= cps <= MAX_CPS else DEFAULT_CPS,
        mode=mode if mode in MODES else MODE_BURST,
        hotkey=_read_hotkey(data.get("hotkey")))


def _read_hotkey(data):
    if not isinstance(data, dict):
        return DEFAULT_HOTKEY
    vk, modifiers = data.get("key"), data.get("modifiers")
    if (type(vk) is not int or not 1 <= vk <= 254 or not isinstance(modifiers, list)
            or any(name not in list(MODIFIER_LABELS) for name in modifiers)):
        return DEFAULT_HOTKEY
    return Hotkey(vk, frozenset(modifiers))


def save(path, settings):
    """Write settings; not being able to save must never stop the app."""
    data = {"cps": settings.cps, "mode": settings.mode,
            "hotkey": {"key": settings.hotkey.vk, "modifiers": sorted(settings.hotkey.modifiers)}}
    try:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        # Replace in one step, so a crash can't leave a half-written file
        with open(path + ".tmp", "w", encoding="utf-8") as file:
            json.dump(data, file, indent=2)
        os.replace(path + ".tmp", path)
    except OSError:
        pass
