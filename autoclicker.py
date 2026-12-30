import os
import sys
from queue import Empty, SimpleQueue

import customtkinter as ctk
from pynput.mouse import Controller, Listener

import settings
import windows
from click_booster import MODE_BURST, MODE_HOLD, ClickBooster
from hotkey import HotkeyListener
from settings import DEFAULT_CPS, MAX_CPS, MIN_CPS, SETTINGS_PATH, Settings

__version__ = "1.0.0"
TITLE = "Lemon Client"

BACKGROUND = "#17181a"
CARD = "#222427"
CONTROL = "#34373b"
CONTROL_HOVER = "#43474c"
TEXT = "#f2f2f0"
MUTED = "#9da1a6"
ACCENT = "#f5d021"
ACCENT_HOVER = "#ffe04a"
ON_ACCENT = "#17181a"  # text on yellow
FONT = "Segoe UI"

MODE_LABELS = {MODE_BURST: "Burst", MODE_HOLD: "Hold"}
MODE_HINTS = {
    MODE_BURST: "click 4 times fast; stops when you stop",
    MODE_HOLD: "hold the mouse button to keep clicking",
}


def resource_path(name):
    # PyInstaller unpacks bundled files to sys._MEIPASS; from source, use this file's folder
    base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, name)


class LemonClient(ctk.CTk):
    def __init__(self, settings_path=None, start_hotkey=True):
        """Without a settings_path nothing is loaded or saved."""
        super().__init__(fg_color=BACKGROUND)
        self.settings_path = settings_path
        self.save_timer = None
        saved = settings.load(settings_path) if settings_path else Settings()
        self.mouse = Controller()
        self.booster = ClickBooster(self.simulate_click, cps=saved.cps, mode=saved.mode)
        self.listener = None
        # Both callbacks run inside the keyboard hook. Never call Tk there, not even after():
        # it waits for the Tk thread, and Windows drops key events when a hook is slow.
        self.hotkey_events = SimpleQueue()
        self.hotkeys = HotkeyListener(
            on_trigger=lambda: self.hotkey_events.put(self.switch.toggle),
            on_captured=lambda hotkey: self.hotkey_events.put(self.on_hotkey_chosen),
            hotkey=saved.hotkey)

        self.title(TITLE)
        self.iconbitmap(resource_path("lemon.ico"))
        self.resizable(False, False)
        self.build_widgets()
        self.set_cps(saved.cps)
        self.set_mode(saved.mode)
        self.show_hotkey()
        self.protocol("WM_DELETE_WINDOW", self.on_close)
        self.bind("<FocusOut>", self.cancel_capture)
        self.update_idletasks()
        self.hwnd = windows.root_window(self.winfo_id())
        hidden = windows.hide_from_capture(self.hwnd)
        self.footer.configure(text=f"v{__version__}  ·  " + (
            "Hidden from screen sharing" if hidden else "Visible in screen sharing"))
        if start_hotkey:  # tests leave the real keyboard hook off
            self.hotkeys.start()
            self.poll_hotkey_events()
            self.watch_input_blocked()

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
        modes = ctk.CTkFrame(card, fg_color=CONTROL, corner_radius=6)
        modes.grid(row=6, column=1, sticky="e", padx=(0, 16))
        self.mode_buttons = {}
        for mode, label in MODE_LABELS.items():
            button = ctk.CTkButton(modes, text=label, width=54, height=24, corner_radius=5,
                                   font=(FONT, 13), command=lambda mode=mode: self.set_mode(mode))
            button.pack(side="left", padx=2, pady=2)
            self.mode_buttons[mode] = button
        self.mode_hint = ctk.CTkLabel(card, text="", font=(FONT, 11),
                                      text_color=MUTED)
        self.mode_hint.grid(row=7, column=0, columnspan=2, sticky="w", padx=16, pady=(2, 0))

        self._divider(card, row=8)

        # Hotkey row
        ctk.CTkLabel(card, text="Toggle hotkey", font=(FONT, 13), text_color=TEXT).grid(
            row=9, column=0, sticky="w", padx=(16, 0))
        self.hotkey_button = ctk.CTkButton(card, width=120, height=28, corner_radius=6,
                                           font=(FONT, 13), fg_color=CONTROL,
                                           hover_color=CONTROL_HOVER, border_width=1,
                                           command=self.toggle_capture)
        self.hotkey_button.grid(row=9, column=1, sticky="e", padx=(0, 16))
        self.hotkey_hint = ctk.CTkLabel(card, text="", font=(FONT, 11),
                                        text_color=MUTED)
        self.hotkey_hint.grid(row=10, column=0, columnspan=2, sticky="w", padx=16, pady=(2, 14))

        self.footer = ctk.CTkLabel(self, text="", font=(FONT, 11), text_color=MUTED, height=16)
        self.footer.pack(pady=(0, 10))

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
        self.save_soon()

    def set_mode(self, mode):
        """Switch click mode; end any boost that was running under the old mode."""
        self.booster.stop()
        self.booster.mode = mode
        for name, button in self.mode_buttons.items():
            chosen = name == mode
            button.configure(fg_color=ACCENT if chosen else CONTROL,
                             hover_color=ACCENT_HOVER if chosen else CONTROL_HOVER,
                             text_color=ON_ACCENT if chosen else TEXT)
        self.mode_hint.configure(text=MODE_HINTS[mode])
        self.save_soon()

    def save_soon(self):
        """Save once changes settle, so dragging the slider doesn't write every step."""
        if self.settings_path:
            if self.save_timer is not None:
                self.after_cancel(self.save_timer)
            self.save_timer = self.after(500, self.save)

    def save(self):
        self.save_timer = None
        if self.settings_path:
            settings.save(self.settings_path, Settings(
                self.booster.cps, self.booster.mode, self.hotkeys.hotkey))

    def watch_input_blocked(self):
        self.stop_if_input_blocked()
        self.after(100, self.watch_input_blocked)

    def stop_if_input_blocked(self):
        """End a boost on the lock screen or an admin prompt: the release would go unseen."""
        if self.listener is not None and windows.input_blocked():
            self.booster.stop()

    def poll_hotkey_events(self):
        self.handle_hotkey_events()
        self.after(20, self.poll_hotkey_events)

    def handle_hotkey_events(self):
        while True:
            try:
                action = self.hotkey_events.get_nowait()
            except Empty:
                return
            action()

    def toggle_capture(self):
        """Wait for the user to press the new hotkey, or give up waiting."""
        if self.hotkeys.capturing:
            self.cancel_capture()
            return
        self.hotkeys.capture()
        self.hotkey_button.configure(text="Press a key…", text_color=ACCENT, border_color=ACCENT)
        self.hotkey_hint.configure(text="Esc to cancel")

    def cancel_capture(self, event=None):
        if self.hotkeys.capturing:
            self.hotkeys.cancel()
            self.show_hotkey()

    def on_hotkey_chosen(self):
        self.show_hotkey()
        self.save_soon()

    def show_hotkey(self):
        self.hotkey_button.configure(text=self.hotkeys.hotkey.label, text_color=TEXT,
                                     border_color=CONTROL)
        self.hotkey_hint.configure(text="click, then press the key you want")

    def on_switch(self):
        if self.switch.get():
            self.listener = Listener(on_click=self.on_mouse)
            self.listener.start()
            self.status.configure(text="On", text_color=ACCENT)
        else:
            if self.listener is not None:
                self.listener.stop()
                self.listener = None
            self.booster.stop()
            self.status.configure(text="Off", text_color=MUTED)

    def on_mouse(self, x, y, button, pressed, injected):
        """Mouse listener callback, on pynput's thread."""
        # Boosting presses on our own window would flip the switch right back.
        # Releases always go through, so a hold that ends here still ends.
        if pressed and not injected and self.is_own_window(x, y):
            return
        self.booster.on_click(x, y, button, pressed, injected)

    def is_own_window(self, x, y):
        return windows.window_at(x, y) == self.hwnd

    def simulate_click(self, button):
        # Restore the position in case the click event changes it
        pos = self.mouse.position
        self.mouse.click(button)
        self.mouse.position = pos

    def on_close(self):
        self.save()
        if self.listener is not None:
            self.listener.stop()
        self.hotkeys.stop()
        self.booster.stop()
        self.destroy()


def main():
    instance = windows.claim_single_instance("LemonClient")
    if instance is None:
        windows.show_window(TITLE)
        return
    ctk.set_appearance_mode("dark")
    LemonClient(settings_path=SETTINGS_PATH).mainloop()


if __name__ == "__main__":
    main()
