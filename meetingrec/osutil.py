"""The few things that differ between Windows, macOS and Linux."""

import os
import subprocess
import sys
from pathlib import Path

WINDOWS = sys.platform == "win32"
MACOS = sys.platform == "darwin"
LINUX = sys.platform.startswith("linux")

# (sans-serif, monospace) UI fonts; Tk falls back to its default if one is missing.
if WINDOWS:
    FONTS = ("Segoe UI", "Consolas")
elif MACOS:
    FONTS = ("Helvetica Neue", "Menlo")
else:
    FONTS = ("DejaVu Sans", "DejaVu Sans Mono")


def config_dir() -> Path:
    """Per-user folder for settings.json."""
    home = Path.home()
    if WINDOWS:
        appdata = os.environ.get("APPDATA")
        base = Path(appdata) if appdata else home / "AppData" / "Roaming"
    elif MACOS:
        base = home / "Library" / "Application Support"
    else:
        xdg = os.environ.get("XDG_CONFIG_HOME")
        base = Path(xdg) if xdg else home / ".config"
    return base / "MeetingRecorder"


def documents_dir() -> Path:
    """The user's Documents folder (OneDrive-synced on Windows when set up)."""
    home = Path.home()
    if WINDOWS:
        onedrive = os.environ.get("OneDrive") or os.environ.get("OneDriveCommercial")
        return (Path(onedrive) / "Documents") if onedrive else home / "Documents"
    if LINUX:
        try:   # localized names such as ~/Dokumente
            out = subprocess.run(["xdg-user-dir", "DOCUMENTS"], capture_output=True,
                                 text=True, timeout=5).stdout.strip()
            if out and Path(out) != home:
                return Path(out)
        except (OSError, subprocess.SubprocessError):
            pass
    return home / "Documents"


def on_external_power() -> bool:
    """Whether the machine is on AC power (mains), rather than running on battery.

    True on AC power, and also whenever it can't be told for sure -- a desktop with no
    battery, an unknown charging state, or psutil being unavailable -- so auto-processing
    is only ever held back when we are certain the machine is on battery.
    """
    try:
        import psutil
        battery = psutil.sensors_battery()
    except Exception:
        return True
    if battery is None or battery.power_plugged is None:
        return True
    return bool(battery.power_plugged)


def set_dark_titlebar(window) -> None:
    """Give a Tk window the dark Windows 11 title bar. No-op off Windows."""
    if not WINDOWS:
        return
    try:
        import ctypes
        window.update_idletasks()
        hwnd = ctypes.windll.user32.GetParent(window.winfo_id())
        value = ctypes.c_int(1)
        # DWMWA_USE_IMMERSIVE_DARK_MODE is 20; older Windows 10 builds used 19.
        for attribute in (20, 19):
            if ctypes.windll.dwmapi.DwmSetWindowAttribute(
                    hwnd, attribute, ctypes.byref(value), ctypes.sizeof(value)) == 0:
                break
        # Force the non-client area (title bar) to repaint with the new attribute --
        # needed for a window that is already on screen, e.g. a dialog opened after start-up.
        swp = 0x0001 | 0x0002 | 0x0004 | 0x0020   # NOSIZE | NOMOVE | NOZORDER | FRAMECHANGED
        ctypes.windll.user32.SetWindowPos(hwnd, 0, 0, 0, 0, 0, swp)
    except Exception:
        pass


def dark_scrollbar(scrollbar, trough: str = "#181825") -> None:
    """Recolour a classic Tk Scrollbar to fit the dark theme (it is Tk-drawn, so this
    works where the default looks light/native). No-op if the options aren't supported."""
    try:
        scrollbar.config(troughcolor=trough, bg="#45475a", activebackground="#585b70",
                         relief="flat", bd=0, highlightthickness=0, elementborderwidth=0,
                         width=12)
    except Exception:
        pass


def set_rounded_corners(window, small: bool = False) -> None:
    """Give a window rounded corners on Windows 11. No-op elsewhere (older Windows
    just keeps square corners). Works for borderless (overrideredirect) windows too."""
    if not WINDOWS:
        return
    try:
        import ctypes

        window.update_idletasks()
        hwnd = ctypes.windll.user32.GetParent(window.winfo_id()) or window.winfo_id()
        # DWMWA_WINDOW_CORNER_PREFERENCE = 33; DWMWCP_ROUND = 2, DWMWCP_ROUNDSMALL = 3
        pref = ctypes.c_int(3 if small else 2)
        ctypes.windll.dwmapi.DwmSetWindowAttribute(hwnd, 33, ctypes.byref(pref),
                                                    ctypes.sizeof(pref))
    except Exception:
        pass


def flash_taskbar(window) -> None:
    """Flash the window's taskbar button until the user brings it to the front.

    A reliable "look at me" cue when a corner prompt could be hidden behind a
    fullscreen meeting. No-op off Windows (and if the window is already in front).
    """
    if not WINDOWS:
        return
    try:
        import ctypes
        from ctypes import wintypes

        window.update_idletasks()
        hwnd = ctypes.windll.user32.GetParent(window.winfo_id())

        class FLASHWINFO(ctypes.Structure):
            _fields_ = [("cbSize", wintypes.UINT), ("hwnd", wintypes.HWND),
                        ("dwFlags", wintypes.DWORD), ("uCount", wintypes.UINT),
                        ("dwTimeout", wintypes.DWORD)]

        flashw_all, flashw_timernofg = 0x3, 0xC   # caption + taskbar, until foreground
        info = FLASHWINFO(ctypes.sizeof(FLASHWINFO), hwnd,
                          flashw_all | flashw_timernofg, 0, 0)
        ctypes.windll.user32.FlashWindowEx(ctypes.byref(info))
    except Exception:
        pass


def open_path(path: Path) -> None:
    """Open a folder or file with the system's default app."""
    if WINDOWS:
        os.startfile(str(path))
    elif MACOS:
        subprocess.Popen(["open", str(path)])
    else:
        subprocess.Popen(["xdg-open", str(path)])


def open_in_text_editor(path: Path) -> None:
    if WINDOWS:
        subprocess.Popen(["notepad.exe", str(path)])
    elif MACOS:
        subprocess.Popen(["open", "-t", str(path)])
    else:
        subprocess.Popen(["xdg-open", str(path)])
