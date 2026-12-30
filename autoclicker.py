import os
import sys

import customtkinter as ctk
from pynput.mouse import Controller, Listener

from click_booster import ClickBooster

MIN_CPS, MAX_CPS, DEFAULT_CPS = 1, 100, 20

BACKGROUND = "#17181a"
CARD = "#222427"
CONTROL = "#34373b"
CONTROL_HOVER = "#43474c"
TEXT = "#f2f2f0"
MUTED = "#9da1a6"
ACCENT = "#f5d021"
ACCENT_HOVER = "#ffe04a"
FONT = "Segoe UI"


def resource_path(name):
    # PyInstaller unpacks bundled files to sys._MEIPASS; from source, use this file's folder
    base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, name)


class LemonClient(ctk.CTk):
    def __init__(self):
        super().__init__(fg_color=BACKGROUND)
        self.mouse = Controller()
        self.booster = ClickBooster(self.simulate_click, cps=DEFAULT_CPS)
        self.listener = None

        self.title("Lemon Client")
        self.iconbitmap(resource_path("lemon.ico"))
        self.resizable(False, False)
        self.build_widgets()
        self.set_cps(DEFAULT_CPS)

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

        ctk.CTkFrame(card, height=1, fg_color=CONTROL).grid(
            row=2, column=0, columnspan=2, sticky="ew", padx=16, pady=12)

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
        self.slider.grid(row=4, column=0, columnspan=2, padx=12, pady=(10, 16))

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

    def on_switch(self):
        if self.switch.get():
            self.listener = Listener(on_click=self.booster.on_click)
            self.listener.start()
            self.status.configure(text="On", text_color=ACCENT)
        else:
            self.listener.stop()
            self.listener = None
            self.booster.stop()
            self.status.configure(text="Off", text_color=MUTED)

    def simulate_click(self, button):
        # Restore the position in case the click event changes it
        pos = self.mouse.position
        self.mouse.click(button)
        self.mouse.position = pos


if __name__ == "__main__":
    ctk.set_appearance_mode("dark")
    LemonClient().mainloop()
