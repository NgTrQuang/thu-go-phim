"""Chế độ cơ bản cho hệ điều hành chưa được hỗ trợ đầy đủ (macOS, Linux).

Linh vật vẫn hiện, kéo thả được, tay cầm chuột theo con trỏ (Tk tự đọc vị trí chuột),
cửa sổ Tuỳ chỉnh dùng đầy đủ. Chưa có: nghe phím toàn hệ thống, nhận biết nhạc/họp/video,
khởi động cùng máy. Không dùng thư viện ngoài, không đụng tới quyền hệ thống nào.

Lưu ý: phần macOS ở đây CHƯA được chạy thử trên máy Mac thật.
"""
import os
import sys

NAME = "macos" if sys.platform == "darwin" else "basic"
FULL = False
NOTE = "Chế độ cơ bản: chưa nghe phím & nhạc trên hệ điều hành này"
AUTOSTART_LABEL = "Khởi động cùng máy (chưa hỗ trợ trên hệ điều hành này)"
set_autostart = None
KeyHook = None
Tray = None              # chưa có biểu tượng khay / thanh menu
fullscreen_on = None     # chưa biết được app toàn màn hình
# macOS: chuột phải là Button-2, hoặc Ctrl + bấm chuột trái
RIGHT_CLICK = ("<Button-2>", "<Control-Button-1>") if sys.platform == "darwin" else ("<Button-3>",)
OPAQUE_BG = "#f1f3f5"     # nền dự phòng khi không làm được trong suốt


def notify_running():
    return False


def single_instance():
    return True              # chưa kiểm tra trên hệ điều hành này


def setup_process():
    if sys.platform == "win32":          # chạy thử chế độ cơ bản trên Windows: giữ đúng toạ độ màn hình
        from .windows import setup_process as win_setup
        win_setup()


def setup_window(root):
    """Thử làm trong suốt theo từng hệ; không được thì dùng nền sáng."""
    if sys.platform == "win32":          # chạy thử chế độ cơ bản trên Windows
        root.config(bg="#ff00fe")
        root.attributes("-transparentcolor", "#ff00fe")
        return "#ff00fe"
    if sys.platform == "darwin":
        try:
            root.attributes("-transparent", True)
            root.config(bg="systemTransparent")
            return "systemTransparent"
        except Exception:
            pass
    root.config(bg=OPAQUE_BG)
    return OPAQUE_BG


def settings_dir():
    if sys.platform == "darwin":
        base = os.path.expanduser("~/Library/Application Support")
    elif sys.platform == "win32":
        base = os.environ.get("APPDATA", os.path.expanduser("~"))
    else:
        base = os.environ.get("XDG_CONFIG_HOME") or os.path.expanduser("~/.config")
    return os.path.join(base, "ChoGoPhim")


def key_name_fallback(scan, flags):
    return None


def normalize_app(name):
    return name.strip().lower()


class AudioWatcher:
    """Bản rỗng: luôn báo 'không có app nào phát tiếng'."""

    def __init__(self, browser_kind=lambda: "music"):
        self.browser_kind = browser_kind
        self.enabled = True
        self.extra = {}
        self.kind, self.app, self.level, self.beat = None, "", 0.0, 0.0

    def start(self):
        pass

    def stop(self):
        pass
