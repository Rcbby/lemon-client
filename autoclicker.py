import os
import sys

import customtkinter as ctk
from pynput import keyboard
from pynput.mouse import Controller, Listener

import hotkey
from click_booster import MODE_BURST, MODE_HOLD, ClickBooster

__version__ = "1.0.0"

MIN_CPS, MAX_CPS, DEFAULT_CPS = 1, 100, 20
DEFAULT_HOTKEY = "F6"

BACKGROUND = "#17181a"
CARD = "#222427"
CONTROL = "#34373b"
CONTROL_HOVER = "#43474c"
TEXT = "#f2f2f0"
MUTED = "#9da1a6"
ACCENT = "#f5d021"
ACCENT_HOVER = "#ffe04a"
DANGER = "#d9534f"
FONT = "Segoe UI"

MODE_LABELS = {"Burst": MODE_BURST, "Hold": MODE_HOLD}
MODE_HINTS = {
    MODE_BURST: "4 fast clicks start it; stops when you stop",
    MODE_HOLD: "hold the mouse button to keep clicking",
}


def resource_path(name):
    # PyInstaller unpacks bundled files to sys._MEIPASS; from source, use this file's folder
    base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, name)


class LemonClient(ctk.CTk):
    def __init__(self, start_hotkey=True):
        super().__init__(fg_color=BACKGROUND)
        self.mouse = Controller()
        self.booster = ClickBooster(self.simulate_click, cps=DEFAULT_CPS, mode=MODE_BURST)
        self.listener = None
        self._hotkeys = None
        self._start_hotkey = start_hotkey  # tests turn off the real keyboard hook
        self.hotkey = DEFAULT_HOTKEY

        self.title(f"Lemon Client {__version__}")
        self.iconbitmap(resource_path("lemon.ico"))
        self.resizable(False, False)
        self.build_widgets()
        self.set_cps(DEFAULT_CPS)
        self.apply_hotkey()
        self.protocol("WM_DELETE_WINDOW", self.on_close)

    def build_widgets(self):
        card = ctk.CTkFrame(self, fg_color=CARD, corner_radius=10)
        card.pack(padx=12, pady=12)
        card.grid_columnconfigure(0, weight=1)

        # On/off row
        ctk.CTkLabel(card, text="Autoclicker", font=(FONT, 15, "bold"), text_color=TEXT,
                     height=22).grid(row=0, column=0, sticky="w", padx=(16, 0), pady=(14, 0))
        self.status = ctk.CTkLabel(card, text="Off", font=(FONT, 12), text_color=MUTED, height=18)
        self.status.grid(row=1, column=0, sticky="w", padx=(16, 0))
        self.switch = ctk.CTkSwitch(card, text="", width=44, command=self.on_switch,
                                    fg_color=CONTROL, progress_color=ACCENT,
                                    button_color=TEXT, button_hover_color="white")
        self.switch.grid(row=0, column=1, rowspan=2, sticky="e", padx=(0, 16), pady=(14, 0))

        self._divider(card, row=2)

        # CPS row
        ctk.CTkLabel(card, text="Clicks per second", font=(FONT, 13), text_color=TEXT).grid(
            row=3, column=0, sticky="w", padx=(16, 0))
        stepper = ctk.CTkFrame(card, fg_color="transparent")
        stepper.grid(row=3, column=1, sticky="e", padx=(0, 16))
        self.minus = self.step_button(stepper, "−", -1)
        self.minus.pack(side="left")
        self.cps_label = ctk.CTkLabel(stepper, width=40, font=(FONT, 15, "bold"), text_color=ACCENT)
        self.cps_label.pack(side="left")
        self.plus = self.step_button(stepper, "+", 1)
        self.plus.pack(side="left")

        # One step per whole number
        self.slider = ctk.CTkSlider(card, from_=MIN_CPS, to=MAX_CPS,
                                    number_of_steps=MAX_CPS - MIN_CPS, command=self.set_cps,
                                    width=268, height=16, fg_color=CONTROL, progress_color=ACCENT,
                                    button_color=ACCENT, button_hover_color=ACCENT_HOVER)
        self.slider.grid(row=4, column=0, columnspan=2, padx=12, pady=(10, 14))

        self._divider(card, row=5)

        # Mode row
        ctk.CTkLabel(card, text="Mode", font=(FONT, 13), text_color=TEXT).grid(
            row=6, column=0, sticky="w", padx=(16, 0))
        self.mode_button = ctk.CTkSegmentedButton(
            card, values=list(MODE_LABELS), command=self.on_mode,
            fg_color=CONTROL, selected_color=ACCENT, selected_hover_color=ACCENT_HOVER,
            unselected_color=CONTROL, unselected_hover_color=CONTROL_HOVER,
            text_color=TEXT)
        self.mode_button.set("Burst")
        self.mode_button.grid(row=6, column=1, sticky="e", padx=(0, 16))
        self.mode_hint = ctk.CTkLabel(card, text=MODE_HINTS[MODE_BURST], font=(FONT, 11),
                                      text_color=MUTED)
        self.mode_hint.grid(row=7, column=0, columnspan=2, sticky="w", padx=16, pady=(2, 0))

        self._divider(card, row=8)

        # Hotkey row
        ctk.CTkLabel(card, text="Toggle hotkey", font=(FONT, 13), text_color=TEXT).grid(
            row=9, column=0, sticky="w", padx=(16, 0))
        self.hotkey_entry = ctk.CTkEntry(card, width=110, justify="center", font=(FONT, 13),
                                         fg_color=CONTROL, border_color=CONTROL, text_color=TEXT)
        self.hotkey_entry.insert(0, self.hotkey)
        self.hotkey_entry.bind("<KeyRelease>", self.on_hotkey_change)
        self.hotkey_entry.grid(row=9, column=1, sticky="e", padx=(0, 16))
        self.hotkey_hint = ctk.CTkLabel(card, text="e.g. F6, ctrl+shift+k", font=(FONT, 11),
                                        text_color=MUTED)
        self.hotkey_hint.grid(row=10, column=0, columnspan=2, sticky="w", padx=16, pady=(2, 16))

    def _divider(self, card, row):
        ctk.CTkFrame(card, height=1, fg_color=CONTROL).grid(
            row=row, column=0, columnspan=2, sticky="ew", padx=16, pady=10)

    def step_button(self, parent, text, step):
        return ctk.CTkButton(parent, text=text, width=26, height=26, corner_radius=6,
                             font=(FONT, 15), fg_color=CONTROL, hover_color=CONTROL_HOVER,
                             text_color=TEXT, command=lambda: self.set_cps(self.booster.cps + step))

    def set_cps(self, value):
        """Keep booster, slider and label on the same whole number."""
        cps = max(MIN_CPS, min(MAX_CPS, round(value)))
        self.booster.cps = cps
        self.slider.set(cps)
        self.cps_label.configure(text=str(cps))

    def on_mode(self, label):
        """Switch click mode; end any boost that was running under the old mode."""
        self.booster.stop()
        mode = MODE_LABELS[label]
        self.booster.mode = mode
        self.mode_hint.configure(text=MODE_HINTS[mode])

    def on_hotkey_change(self, event=None):
        """Validate the typed hotkey; apply it when valid, flag it red when not."""
        text = self.hotkey_entry.get()
        if not hotkey.is_valid(text):
            self.hotkey_entry.configure(border_color=DANGER)
            self.hotkey_hint.configure(text="not a valid hotkey", text_color=DANGER)
            return
        self.hotkey_entry.configure(border_color=CONTROL)
        self.hotkey_hint.configure(text=f"press {hotkey.display(text)} anywhere to toggle",
                                   text_color=MUTED)
        self.hotkey = text
        self.apply_hotkey()

    def apply_hotkey(self):
        """(Re)start the global hotkey listener for the current hotkey."""
        if self._hotkeys is not None:
            self._hotkeys.stop()
            self._hotkeys = None
        if not self._start_hotkey or not hotkey.is_valid(self.hotkey):
            return
        self._hotkeys = keyboard.GlobalHotKeys({hotkey.to_pynput(self.hotkey): self._on_hotkey})
        self._hotkeys.start()

    def _on_hotkey(self):
        # Runs on pynput's thread; bounce the toggle onto the Tk thread
        self.after(0, self.switch.toggle)

    def on_switch(self):
        if self.switch.get():
            self.listener = Listener(on_click=self.booster.on_click)
            self.listener.start()
            self.status.configure(text="On", text_color=ACCENT)
        else:
            if self.listener is not None:
                self.listener.stop()
                self.listener = None
            self.booster.stop()
            self.status.configure(text="Off", text_color=MUTED)

    def simulate_click(self, button):
        # Restore the position in case the click event changes it
        pos = self.mouse.position
        self.mouse.click(button)
        self.mouse.position = pos

    def on_close(self):
        if self.listener is not None:
            self.listener.stop()
        if self._hotkeys is not None:
            self._hotkeys.stop()
        self.booster.stop()
        self.destroy()


if __name__ == "__main__":
    ctk.set_appearance_mode("dark")
    LemonClient().mainloop()
