import PyInstaller.__main__

PyInstaller.__main__.run([
    'main.py',
    '--onefile',
    '--noconsole',
    '--name=LemonClient',
    '--icon=assets/lemon.ico',
    '--add-data=assets/lemon.ico;assets',
    '--hidden-import=pynput.keyboard._win32',
    '--hidden-import=pynput.mouse._win32',
    '--hidden-import=customtkinter',
    '--collect-all=customtkinter',
    '--clean',
])
