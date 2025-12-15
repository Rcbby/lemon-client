import PyInstaller.__main__
import os

PyInstaller.__main__.run([
    'autoclicker.py',
    '--onefile',
    '--noconsole',
    '--name=LemonClient',
    '--hidden-import=pynput.keyboard._win32',
    '--hidden-import=pynput.mouse._win32',
    '--hidden-import=customtkinter',
    '--collect-all=customtkinter',
    '--clean',
    '--distpath=./dist',
    '--workpath=./build',
])
