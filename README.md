# Lemon Client

A small autoclicker for Windows. It adds extra clicks while you click fast or hold a mouse button,
and stops when you do.

![The Lemon Client window](docs/screenshot.png)

> [!WARNING]
> Many online games forbid autoclickers and may ban your account. Check the rules first. You use
> Lemon Client at your own risk.

## Features

- **Burst mode:** click the same button 4 times within a second and extra clicks start. They end
  0.1 seconds after your last click.
- **Hold mode:** hold a button for more than 0.2 seconds and it keeps clicking until you let go.
  Normal short clicks stay single clicks.
- **1 to 100 clicks per second,** for the left and right mouse button. The timing varies a little:
  in Hold mode, 20 CPS gives about 18 to 21 clicks each second.
- **Global hotkey** to turn the autoclicker on and off from any program.
- **Hidden from screen sharing,** see [below](#screen-sharing).
- **Remembers** your CPS, mode and hotkey.

## How to use it

1. Start Lemon Client. Only one copy runs at a time; starting it again brings the open window to
   the front.
2. Set the clicks per second with the slider or the − and + buttons.
3. Choose **Burst** or **Hold**.
4. Turn on the switch at the top, or press the hotkey (F6 by default).

**To change the hotkey,** click the button next to *Toggle hotkey*, then press the key or
combination you want, such as F7 or Ctrl + Shift + K. Esc cancels. Don't pick a plain letter: it
would also turn the autoclicker on and off while you type.

## Screen sharing

The Lemon Client window is always left out of screen shares, recordings and screenshots, so it
doesn't get in the way when you present something else. You still see it on your own screen.

- This can't be turned off, so your own screenshots won't show the window either.
- Only the window is hidden. The taskbar icon stays visible if you share your whole screen, and the
  app appears in Task Manager as usual.
- It needs Windows 10 version 2004 or newer. The bottom of the window shows whether it's hidden.

## Good to know

- **Programs running as administrator** only receive the extra clicks if Lemon Client also runs as
  administrator.
- **Windows or your antivirus may warn you** about the exe because it isn't signed. You can read
  the code here and build it yourself.
- **Clicks on the Lemon Client window** never start extra clicks.
- **Locking the PC or opening an admin prompt** stops any running clicks.
- **Settings** are stored in `%APPDATA%\LemonClient\settings.json`. Delete the file to reset them.
- Lemon Client doesn't connect to the internet or save what you type or click. It listens for key
  presses only to detect the hotkey.

## Run from source

You need Windows and Python 3.13.

```powershell
pip install -r requirements.txt
python main.py
```

Run the tests with `python -m unittest`. They open the window briefly but never click your mouse.

## Project structure

| Path | Contents |
|---|---|
| `main.py` | Starts the app |
| `lemon_client/` | The app: window, click logic, hotkey, settings and Windows calls |
| `tests/` | Automated tests |
| `assets/` | Icon |
| `docs/` | README screenshot |
| `licenses/` | Licences of the bundled libraries |
| `build.py` | Builds the exe |

## Build the exe

```powershell
python build.py
```

This creates `dist\LemonClient.exe`. Use a virtual environment to keep the file small, because
PyInstaller can pick up unrelated packages from a shared Python install.

## Licence

[MIT](LICENSE). The exe also contains other open source software, listed in
[THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).
