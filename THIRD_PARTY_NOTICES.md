# Third-party notices

Lemon Client itself is under the [MIT License](LICENSE). `LemonClient.exe` also contains the
software below, each under its own licence. The full texts are in [`licenses/`](licenses).

| Component | Licence | Source |
|---|---|---|
| [pynput](licenses/pynput-LGPL-3.0.txt) | LGPL-3.0 (builds on [GPL-3.0](licenses/GPL-3.0.txt)) | https://github.com/moses-palmer/pynput |
| [CustomTkinter](licenses/customtkinter.txt) | See licence file | https://github.com/TomSchimansky/CustomTkinter |
| [Roboto font](licenses/Roboto-Apache-2.0.txt), part of CustomTkinter | Apache-2.0 | https://github.com/googlefonts/roboto |
| [darkdetect](licenses/darkdetect-BSD-3-Clause.txt) | BSD-3-Clause | https://github.com/albertosottile/darkdetect |
| [packaging](licenses/packaging-BSD-2-Clause.txt) | Apache-2.0 or BSD-2-Clause | https://github.com/pypa/packaging |
| [six](licenses/six-MIT.txt) | MIT | https://github.com/benjaminp/six |
| [Python](licenses/Python.txt) | PSF-2.0 | https://www.python.org |
| [Tcl/Tk](licenses/Tcl-Tk.txt) | Tcl/Tk licence | https://www.tcl-lang.org |
| [PyInstaller](licenses/PyInstaller.txt) bootloader | GPL-2.0 with an exception for built programs | https://github.com/pyinstaller/pyinstaller |

pynput is used unmodified. To use a different version of it, install that version and rebuild the
exe with `python build.py`, as described in the [README](README.md#build-the-exe).
