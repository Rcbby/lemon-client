import PyInstaller.__main__

PyInstaller.__main__.run([
    'autoclicker.py',
    '--onefile',
    '--noconsole',
    '--name=LemonClient',
    '--icon=lemon.ico',
    '--add-data=lemon.ico;.',
    '--hidden-import=pynput.keyboard._win32',
    '--hidden-import=pynput.mouse._win32',
    '--hidden-import=customtkinter',
    '--collect-all=customtkinter',
    '--clean',
])
