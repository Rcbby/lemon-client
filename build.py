import PyInstaller.__main__
import os

# Get the current directory
current_dir = os.path.dirname(os.path.abspath(__file__))

# Check if icon exists
icon_path = os.path.join(current_dir, "lemon.ico")
if os.path.exists(icon_path):
    print(f"Icon found at: {icon_path}")
else:
    print(f"Icon NOT found at: {icon_path}")
    print("Please make sure 'lemon.ico' is in the same folder as this script")
    # You can create a default icon or exit
    exit(1)

PyInstaller.__main__.run([
    'autoclicker.py',
    '--onefile',
    '--noconsole',
    '--name=LemonClient',
    '--icon=' + icon_path,
    '--hidden-import=pynput.keyboard._win32',
    '--hidden-import=pynput.mouse._win32',
    '--hidden-import=customtkinter',
    '--collect-all=customtkinter',
    '--clean',
])
