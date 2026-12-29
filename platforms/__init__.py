"""Lớp nền tảng: mọi thứ phụ thuộc hệ điều hành đều đi qua đây.

- windows.py: đầy đủ (nghe phím toàn hệ thống, nhận biết nhạc/họp/video, khởi động cùng Windows).
- basic.py:   chế độ cơ bản cho hệ điều hành chưa hỗ trợ (macOS, Linux): linh vật vẫn hiện,
              kéo thả, theo chuột, Tuỳ chỉnh đầy đủ; chỉ không nghe phím và không nhận biết âm thanh.

Mỗi module cung cấp cùng một bộ tên:
    NAME, FULL, NOTE                    tên nền tảng, có đủ tính năng không, ghi chú hiện trong menu
    setup_process()                     gọi một lần trước khi tạo cửa sổ (vd. DPI trên Windows)
    single_instance() -> bool           False nếu app đã đang chạy (không mở bản thứ hai)
    notify_running()                    nhờ bản đang chạy hiện linh vật lên
    setup_window(root) -> màu nền       làm cửa sổ trong suốt, trả về màu nền dùng cho canvas
    settings_dir() -> đường dẫn         thư mục lưu settings.json
    KeyHook                             lớp nghe phím (None nếu không có)
    Tray                                biểu tượng khay hệ thống (None nếu không có)
    fullscreen_on(x, y) -> bool         có app toàn màn hình trên màn hình chứa (x, y) (None nếu không biết)
    key_name_fallback(scan, flags)      tên phím theo hệ điều hành, hoặc None
    AudioWatcher                        theo dõi app đang phát tiếng (bản rỗng nếu không có)
    normalize_app(name)                 chuẩn hoá tên app người dùng nhập ("spotify" -> "spotify.exe")
    AUTOSTART_LABEL, set_autostart(on, script) -> bool   (None nếu không hỗ trợ)
    RIGHT_CLICK                         các sự kiện Tk dùng làm "chuột phải"

Đặt biến môi trường THU_GO_PHIM_PLATFORM=basic để chạy thử chế độ cơ bản ngay trên Windows.
"""
import os
import sys

_forced = os.environ.get("THU_GO_PHIM_PLATFORM", "").strip().lower()

if _forced == "basic" or (not _forced and sys.platform != "win32"):
    from .basic import *  # noqa: F401,F403
    from . import basic as current
else:
    from .windows import *  # noqa: F401,F403
    from . import windows as current
