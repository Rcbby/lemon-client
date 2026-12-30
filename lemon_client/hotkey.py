"""Global toggle hotkey, chosen by pressing it.

Keys are matched by Windows virtual-key code rather than character, so this works on
any keyboard layout and while Ctrl or Shift changes the character.
"""
import ctypes
from dataclasses import dataclass

from pynput.keyboard import Key, Listener

MODIFIER_LABELS = {"ctrl": "Ctrl", "alt": "Alt", "shift": "Shift", "win": "Win"}  # display order
MODIFIER_KEYS = {
    Key.ctrl: "ctrl", Key.ctrl_l: "ctrl", Key.ctrl_r: "ctrl",
    Key.alt: "alt", Key.alt_l: "alt", Key.alt_r: "alt", Key.alt_gr: "alt",
    Key.shift: "shift", Key.shift_l: "shift", Key.shift_r: "shift",
    Key.cmd: "win", Key.cmd_l: "win", Key.cmd_r: "win",
}
SPECIAL_NAMES = {key.value.vk: key.name.replace("_", " ").title() for key in Key}
MAPVK_VK_TO_CHAR = 2


def key_code(key):
    return key.value.vk if isinstance(key, Key) else getattr(key, "vk", None)


def is_key_down(vk):
    return bool(ctypes.windll.user32.GetAsyncKeyState(vk) & 0x8000)


def key_name(vk):
    if vk in SPECIAL_NAMES:
        return SPECIAL_NAMES[vk]
    char = chr(ctypes.windll.user32.MapVirtualKeyW(vk, MAPVK_VK_TO_CHAR) & 0xFFFF)
    if not char.isprintable() or char.isspace():
        return f"Key {vk}"
    return f"Num {char}" if 0x60 <= vk <= 0x6F else char.upper()


@dataclass(frozen=True)
class Hotkey:
    vk: int
    modifiers: frozenset = frozenset()

    @property
    def label(self):
        names = [text for name, text in MODIFIER_LABELS.items() if name in self.modifiers]
        return " + ".join(names + [key_name(self.vk)])


DEFAULT_HOTKEY = Hotkey(Key.f6.value.vk)


class HotkeyListener:
    """Calls `on_trigger()` for the hotkey, and `on_captured(hotkey)` after `capture()`.

    Esc cancels a capture and reports None. Both callbacks run on pynput's thread.
    """

    def __init__(self, on_trigger, on_captured, hotkey=DEFAULT_HOTKEY, is_down=is_key_down):
        self.hotkey = hotkey
        self.capturing = False
        self._on_trigger = on_trigger
        self._on_captured = on_captured
        self._is_down = is_down
        self._held = {}  # held key code -> modifier name, or None for ordinary keys
        self._listener = None

    def start(self):
        self._listener = Listener(on_press=self.press, on_release=self.release)
        self._listener.start()

    def stop(self):
        if self._listener is not None:
            self._listener.stop()
            self._listener = None

    def capture(self):
        """Use the next key press as the hotkey instead of acting on it."""
        self.capturing = True

    def cancel(self):
        self.capturing = False

    def press(self, key):
        # Windows hides releases while the PC is locked (e.g. after Win+L), so drop stale keys
        self._held = {vk: name for vk, name in self._held.items() if self._is_down(vk)}
        vk = key_code(key)
        if vk is None or vk in self._held:
            return  # unknown key, or Windows repeating a key that is held down
        self._held[vk] = MODIFIER_KEYS.get(key)
        if self._held[vk]:
            return  # a modifier only counts together with another key
        modifiers = frozenset(name for name in self._held.values() if name)
        if self.capturing:
            self.capturing = False
            if key == Key.esc:
                self._on_captured(None)
            else:
                self.hotkey = Hotkey(vk, modifiers)
                self._on_captured(self.hotkey)
        elif vk == self.hotkey.vk and self.hotkey.modifiers <= modifiers:
            # Extra modifiers are fine: games often have Shift or Ctrl held down
            self._on_trigger()

    def release(self, key):
        self._held.pop(key_code(key), None)
