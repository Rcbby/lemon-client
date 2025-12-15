import random
import threading
import time
from collections import deque

from pynput.mouse import Listener, Controller, Button

from customtkinter import *

# Auto Clicker Logic down here
# Initialize mouse controller and global state
mouse_controller = Controller()
click_times = deque(maxlen=4)
click_times_lock = threading.Lock()  # Protects the click_times deque

# Use a threading.Event for booster status (thread‑safe)
booster_active = threading.Event()

# Global listener variable to control the mouse listener
global_listener = None

global_cps = 20

# Slider Event hanlder
def slider_event(value):
    global global_cps # declare global variable
    global_cps = int(float(value))
    cps_label.configure(text=f"CPS: {global_cps}")

def on_click(x, y, button, pressed):
    if pressed and button in (Button.left, Button.right):
        now = time.time()
        with click_times_lock:
            click_times.append(now)
            # Check if 4 clicks occurred within 1 second
            if len(click_times) <= 7 and (click_times[-1] - click_times[0] <= 1.0):
                # Only start if a booster isn’t already running
                if not booster_active.is_set():
                    click_times.clear()  # Clear stored clicks to prevent an immediate retrigger
                    booster_active.set()
                    # Pass the button that triggered the boost to the booster thread
                    threading.Thread(target=activate_booster, args=(button,), daemon=True).start()
    # Always return True so the listener continues to work
    return True

def activate_booster(initial_button):
    """
    For 5 seconds, simulate extra clicks without changing the mouse’s apparent position.
    The booster alternates between left and right clicks.
    """
    end_time = time.time() + 0.1  # Booster runs for 5 seconds

    internal_cps = global_cps

    current_button = initial_button
    while time.time() < end_time:
        # Save the current position so that any click doesn’t alter it
        pos = mouse_controller.position

        # Perform the click (this sends an OS-level click event)
        mouse_controller.click(current_button)

        # Restore the position in case the click event changes it.
        # (This is useful if the client application has focus issues.)
        mouse_controller.position = pos

        # Wait a bit before the next click.
        # The sleep duration is randomized so the booster runs roughly at 16-19 clicks/sec.
        time.sleep(1 / random.uniform(internal_cps + 2, internal_cps + 5))
    booster_active.clear()

# Python GUI with Tkinter
app = CTk()
app.geometry("500x400")
app.title("Lemon Client") # Set the title of the window
app.iconbitmap("lemon.ico")
app._set_appearance_mode("red")

# cps per second booster slider
slider = CTkSlider(app,
                    from_=1,
                    to=100,
                    command=slider_event,
                    progress_color="yellow",
                    button_color="white",
                    hover="#4a4d50")
slider.configure(number_of_steps=100)
slider.place(relx=0.5, rely=0.3, anchor=CENTER)

# CPS Label
cps_label = CTkLabel(app, text=f"CPS: {global_cps}", font=("Arial", 16), text_color="yellow")
cps_label.place(relx=0.5, rely=0.4, anchor=CENTER)

# Title
title = CTkLabel(app, text="Lémøn Client", font=("Arial", 24), text_color="yellow")
title.place(relx=0.5, rely=0.1, anchor=CENTER)

# Widget Text for Switch
switchText = CTkLabel(app, text="Activate Autoclicker", font=("Arial", 16))
switchText.place(relx=0.4, rely=0.2, anchor=CENTER)

# Switch Event start Listener
def handle_switch_event():
    global global_listener
    if switch_var.get() == "on":
        if global_listener is None:
            global_listener = Listener(on_click=on_click)
            global_listener.start()
            print("Click booster is running!")
    else:
        if global_listener is not None:
            global_listener.stop()
            global_listener = None
            print("Click booster is off!")

switch_var = StringVar(value="off")
switch = CTkSwitch(app, text="", command=handle_switch_event, variable=switch_var, onvalue="on", offvalue="off", progress_color="yellow")
switch.place(relx=0.7, rely=0.2, anchor=CENTER)

# Start the GUI
app.mainloop()
