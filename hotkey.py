"""Parse user-entered hotkeys into the format pynput's GlobalHotKeys expects.

The user types something friendly like ``F6`` or ``ctrl+shift+k``; pynput wants
``<f6>`` or ``<ctrl>+<shift>+k``. Keep this pure and tested so the GUI only has to
call it.
"""

# Aliases the user might type -> pynput modifier name
MODIFIERS = {
    "ctrl": "ctrl", "control": "ctrl",
    "alt": "alt", "option": "alt",
    "shift": "shift",
    "cmd": "cmd", "win": "cmd", "super": "cmd", "meta": "cmd",
}

# Non-character keys pynput accepts inside <...>
NAMED_KEYS = {
    "space", "tab", "enter", "esc", "escape", "backspace", "delete",
    "home", "end", "insert", "up", "down", "left", "right",
    "page_up", "page_down", "caps_lock", "print_screen", "pause", "menu",
}
NAMED_KEYS |= {f"f{i}" for i in range(1, 25)}  # f1 .. f24

# Display order and labels for modifiers
_MOD_ORDER = {"ctrl": 0, "alt": 1, "shift": 2, "cmd": 3}
_MOD_LABEL = {"ctrl": "Ctrl", "alt": "Alt", "shift": "Shift", "cmd": "Win"}


def parse(text):
    """Return ``(modifiers, main_key)`` lowercased and normalised.

    ``modifiers`` is a de-duplicated list in display order; ``main_key`` is the
    single non-modifier key. Raises ``ValueError`` for anything invalid.
    """
    if not text or not text.strip():
        raise ValueError("empty hotkey")
    parts = [p.strip().lower() for p in text.split("+")]
    if any(p == "" for p in parts):
        raise ValueError(f"malformed hotkey: {text!r}")

    mods, main = [], None
    for p in parts:
        if p in MODIFIERS:
            mod = MODIFIERS[p]
            if mod not in mods:
                mods.append(mod)
        elif main is None:
            main = p
        else:
            raise ValueError(f"more than one non-modifier key in {text!r}")

    if main is None:
        raise ValueError(f"hotkey needs a non-modifier key: {text!r}")
    if main not in NAMED_KEYS and not (len(main) == 1 and main.isalnum()):
        raise ValueError(f"unsupported key: {main!r}")

    mods.sort(key=lambda m: _MOD_ORDER[m])
    return mods, main


def to_pynput(text):
    """Return the hotkey string for ``pynput.keyboard.GlobalHotKeys``."""
    mods, main = parse(text)
    keys = [f"<{m}>" for m in mods]
    keys.append(f"<{main}>" if main in NAMED_KEYS else main)
    return "+".join(keys)


def display(text):
    """Return a tidy label for the GUI, e.g. ``Ctrl+Shift+K`` or ``F6``."""
    mods, main = parse(text)
    label = [_MOD_LABEL[m] for m in mods]
    if main in NAMED_KEYS:
        label.append(main.upper() if main.startswith("f") and main[1:].isdigit()
                     else main.replace("_", " ").title())
    else:
        label.append(main.upper())
    return "+".join(label)


def is_valid(text):
    try:
        parse(text)
        return True
    except ValueError:
        return False
