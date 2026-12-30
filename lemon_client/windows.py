"""The Windows API calls Lemon Client needs beyond pynput."""
import ctypes
from ctypes import wintypes

user32 = ctypes.WinDLL("user32", use_last_error=True)
kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
wtsapi32 = ctypes.WinDLL("wtsapi32", use_last_error=True)

GA_ROOT = 2
WDA_EXCLUDEFROMCAPTURE = 0x11  # needs Windows 10 version 2004 or newer
DESKTOP_SWITCHDESKTOP = 0x0100
WTS_CURRENT_SESSION = 0xFFFFFFFF
WTS_SESSION_INFO_EX = 25
WTS_SESSIONSTATE_LOCK = 0
ERROR_ALREADY_EXISTS = 183
SW_RESTORE = 9


def _declare(function, result, *arguments):
    function.restype, function.argtypes = result, arguments


_declare(user32.WindowFromPoint, wintypes.HWND, wintypes.POINT)
_declare(user32.GetAncestor, wintypes.HWND, wintypes.HWND, wintypes.UINT)
_declare(user32.SetWindowDisplayAffinity, wintypes.BOOL, wintypes.HWND, wintypes.DWORD)
_declare(user32.OpenInputDesktop, wintypes.HANDLE, wintypes.DWORD, wintypes.BOOL, wintypes.DWORD)
_declare(user32.CloseDesktop, wintypes.BOOL, wintypes.HANDLE)
_declare(user32.FindWindowW, wintypes.HWND, wintypes.LPCWSTR, wintypes.LPCWSTR)
_declare(user32.ShowWindow, wintypes.BOOL, wintypes.HWND, ctypes.c_int)
_declare(user32.SetForegroundWindow, wintypes.BOOL, wintypes.HWND)
_declare(kernel32.CreateMutexW, wintypes.HANDLE, wintypes.LPVOID, wintypes.BOOL, wintypes.LPCWSTR)
_declare(kernel32.CloseHandle, wintypes.BOOL, wintypes.HANDLE)
_declare(wtsapi32.WTSQuerySessionInformationW, wintypes.BOOL, wintypes.HANDLE, wintypes.DWORD,
         ctypes.c_int, ctypes.POINTER(ctypes.c_void_p), ctypes.POINTER(wintypes.DWORD))
_declare(wtsapi32.WTSFreeMemory, None, ctypes.c_void_p)


class _SessionInfo(ctypes.Structure):
    """The start of WTSINFOEXW; its union is 8-byte aligned, hence the padding."""
    _fields_ = [("level", wintypes.DWORD), ("padding", wintypes.DWORD),
                ("session_id", wintypes.ULONG), ("state", ctypes.c_int),
                ("flags", wintypes.LONG)]


def root_window(hwnd):
    return user32.GetAncestor(hwnd, GA_ROOT)


def window_at(x, y):
    """Return the top-level window at a screen position."""
    return root_window(user32.WindowFromPoint(wintypes.POINT(int(x), int(y))))


def hide_from_capture(hwnd):
    """Leave a window out of screen shares and screenshots; return whether it worked."""
    return bool(user32.SetWindowDisplayAffinity(hwnd, WDA_EXCLUDEFROMCAPTURE))


def session_locked():
    info, size = ctypes.c_void_p(), wintypes.DWORD()
    if not wtsapi32.WTSQuerySessionInformationW(None, WTS_CURRENT_SESSION, WTS_SESSION_INFO_EX,
                                                ctypes.byref(info), ctypes.byref(size)):
        return False
    try:
        return _SessionInfo.from_address(info.value).flags == WTS_SESSIONSTATE_LOCK
    finally:
        wtsapi32.WTSFreeMemory(info)


def secure_desktop_active():
    """True while an admin prompt or the sign-in screen has the mouse and keyboard."""
    desktop = user32.OpenInputDesktop(0, False, DESKTOP_SWITCHDESKTOP)
    if not desktop:
        return True
    user32.CloseDesktop(desktop)
    return False


def input_blocked():
    """True while Windows keeps mouse and keyboard events from this app."""
    return secure_desktop_active() or session_locked()


def claim_single_instance(name):
    """Return a handle to keep while running, or None if another copy already has it."""
    handle = kernel32.CreateMutexW(None, False, f"Local\\{name}")
    if handle and ctypes.get_last_error() == ERROR_ALREADY_EXISTS:
        kernel32.CloseHandle(handle)
        return None
    return handle


def show_window(title):
    """Bring an already open Tk window to the front."""
    hwnd = user32.FindWindowW("TkTopLevel", title)
    if hwnd:
        user32.ShowWindow(hwnd, SW_RESTORE)
        user32.SetForegroundWindow(hwnd)
