"""Nền tảng Windows: đầy đủ tính năng."""
import ctypes
import os
import sys

from .win_audio import AudioWatcher  # noqa: F401
from .win_keyhook import KeyHook, key_name_fallback  # noqa: F401
from .win_fullscreen import fullscreen_on  # noqa: F401
from .win_tray import Tray  # noqa: F401

NAME = "windows"
FULL = True
NOTE = ""
AUTOSTART_LABEL = "Khởi động cùng Windows"
RIGHT_CLICK = ("<Button-3>",)
TRANSPARENT = "#ff00fe"   # màu "khoá" — mọi điểm ảnh màu này trở nên trong suốt
_RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"
_RUN_VALUE = "ChoGoPhim"


def setup_process():
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        pass


def setup_window(root):
    root.config(bg=TRANSPARENT)
    root.attributes("-transparentcolor", TRANSPARENT)
    return TRANSPARENT


def settings_dir():
    return os.path.join(os.environ.get("APPDATA", os.path.expanduser("~")), "ChoGoPhim")


def normalize_app(name):
    name = name.strip().lower()
    return name if not name or name.endswith(".exe") else name + ".exe"


def set_autostart(on, script):
    """Bật/tắt khởi động cùng Windows (chỉ ghi vào HKEY_CURRENT_USER của bạn)."""
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, _RUN_KEY, 0, winreg.KEY_SET_VALUE) as k:
            if on:
                exe = os.path.join(os.path.dirname(sys.executable), "pythonw.exe")
                if not os.path.exists(exe):
                    exe = sys.executable
                winreg.SetValueEx(k, _RUN_VALUE, 0, winreg.REG_SZ, f'"{exe}" "{script}"')
            else:
                try:
                    winreg.DeleteValue(k, _RUN_VALUE)
                except FileNotFoundError:
                    pass
        return True
    except Exception:
        return False
