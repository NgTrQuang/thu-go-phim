"""Nền tảng Windows: đầy đủ tính năng."""
import ctypes
import os
import sys

from .win_audio import AudioWatcher  # noqa: F401
from .win_keyhook import KeyHook, key_name_fallback  # noqa: F401
from .win_fullscreen import fullscreen_on  # noqa: F401
from .win_tray import Tray, notify_running  # noqa: F401

NAME = "windows"
FULL = True
NOTE = ""
AUTOSTART_LABEL = "Khởi động cùng Windows"
RIGHT_CLICK = ("<Button-3>",)
TRANSPARENT = "#ff00fe"   # màu "khoá" — mọi điểm ảnh màu này trở nên trong suốt
_RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"
_RUN_VALUE = "ChoGoPhim"


_mutex = None


def single_instance():
    """True nếu đây là bản duy nhất đang chạy (khoá theo người dùng hiện tại)."""
    global _mutex
    k32 = ctypes.WinDLL("kernel32", use_last_error=True)
    k32.CreateMutexW.restype = ctypes.c_void_p
    _mutex = k32.CreateMutexW(None, False, "Local\\ThuGoPhim-single-instance")
    return ctypes.get_last_error() != 183          # ERROR_ALREADY_EXISTS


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


def autostart_command(script):
    """Lệnh chạy app khi khởi động: chính file .exe nếu đã đóng gói, nếu không thì pythonw + file .py."""
    if getattr(sys, "frozen", False):
        return f'"{sys.executable}"'
    exe = os.path.join(os.path.dirname(sys.executable), "pythonw.exe")
    if not os.path.exists(exe):
        exe = sys.executable
    return f'"{exe}" "{script}"'


def set_autostart(on, script):
    """Bật/tắt khởi động cùng Windows (chỉ ghi vào HKEY_CURRENT_USER của bạn)."""
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, _RUN_KEY, 0, winreg.KEY_SET_VALUE) as k:
            if on:
                winreg.SetValueEx(k, _RUN_VALUE, 0, winreg.REG_SZ, autostart_command(script))
            else:
                try:
                    winreg.DeleteValue(k, _RUN_VALUE)
                except FileNotFoundError:
                    pass
        return True
    except Exception:
        return False
