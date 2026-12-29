"""Kiểm thử phần đóng gói: lệnh khởi động cùng Windows đúng cho cả bản .py lẫn .exe, file .ico hợp lệ."""
import os, sys, tempfile
APP_DIR = sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, APP_DIR); sys.path.insert(0, os.path.join(APP_DIR, "tools"))
from platforms import windows
import build
ok = []
def check(c, l): ok.append(bool(c)); print(("PASS " if c else "FAIL ") + l)

cmd = windows.autostart_command(r"Q:\app\cho_go_phim.py")
check(cmd.endswith('"Q:\\app\\cho_go_phim.py"') and "python" in cmd.lower(), f"bản .py: {cmd}")
saved = getattr(sys, "frozen", None), sys.executable
sys.frozen, sys.executable = True, r"C:\Apps\ThuGoPhim.exe"
try:
    cmd = windows.autostart_command(r"C:\Temp\_MEI1\cho_go_phim.py")
    check(cmd == '"C:\\Apps\\ThuGoPhim.exe"', f"bản .exe: chỉ chạy chính file exe ({cmd}), không trỏ vào thư mục tạm")
finally:
    if saved[0] is None:
        del sys.frozen
    else:
        sys.frozen = saved[0]
    sys.executable = saved[1]

path = os.path.join(tempfile.mkdtemp(), "icon.ico")
build.write_ico(path)
data = open(path, "rb").read()
count = int.from_bytes(data[4:6], "little")
sizes = [data[6 + 16 * i] or 256 for i in range(count)]
check(data[:4] == b"\0\0\1\0" and sizes == list(build.ICO_SIZES), f"file .ico hợp lệ, {count} kích thước: {sizes}")
ends = [int.from_bytes(data[6 + 16 * i + 12:6 + 16 * i + 16], "little") + int.from_bytes(data[6 + 16 * i + 8:6 + 16 * i + 12], "little")
        for i in range(count)]
check(max(ends) == len(data), "  các ảnh trong .ico nằm gọn trong file")
print(f"{sum(ok)}/{len(ok)} đạt")
