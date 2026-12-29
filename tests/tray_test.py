"""Kiểm thử biểu tượng khay hệ thống (Windows). Gửi sự kiện chuột giả lập vào cửa sổ ẩn của khay,
không bấm chuột thật, không đụng cài đặt thật."""
import ctypes, ctypes.wintypes as wt, os, sys, tempfile, threading, time
APP_DIR = sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, APP_DIR)
import cho_go_phim as app
from platforms import win_tray
app.SETTINGS_PATH = os.path.join(tempfile.mkdtemp(), "settings.json")


class FakeAudio:
    enabled = True; kind = None; app = ""; level = 0.0; beat = 0.0; extra = {}
    def start(self): pass
    def stop(self): pass


app.platforms.AudioWatcher = lambda **kw: FakeAudio()
ok = []
def check(c, l): ok.append(bool(c)); print(("PASS " if c else "FAIL ") + l)


class NOTIFYICONIDENTIFIER(ctypes.Structure):
    _fields_ = [("cbSize", wt.DWORD), ("hWnd", wt.HWND), ("uID", wt.UINT), ("guidItem", win_tray.GUID)]


def icon_visible(hwnd):
    nii = NOTIFYICONIDENTIFIER(ctypes.sizeof(NOTIFYICONIDENTIFIER), hwnd, 1)
    rc = wt.RECT()
    return ctypes.windll.shell32.Shell_NotifyIconGetRect(ctypes.byref(nii), ctypes.byref(rc)) == 0


def click(tray, msg):
    ctypes.windll.user32.PostMessageW(tray._hwnd, win_tray.WM_TRAY, 1, msg)


pet = app.Pet(); pet.stop_hook()
tray = pet.tray
hwnd = tray._hwnd if tray else None
labels = lambda: [pet.menu.entrycget(i, "label") for i in range(pet.menu.index("end") + 1)
                  if pet.menu.type(i) != "separator"]
steps = []


def later(ms, fn):
    steps.append((ms, fn))


def run_steps():
    if steps:
        ms, fn = steps.pop(0)
        pet.root.after(ms, lambda: (fn(), run_steps()))


def s1():
    check(tray is not None and tray.ok, "tạo được biểu tượng ở khay")
    check(hwnd and icon_visible(hwnd), "biểu tượng đang hiện trên khay")
    check(any(l.startswith("Ẩn linh vật") for l in labels()), "menu có mục Ẩn linh vật")
    check("Đưa về góc màn hình" in labels(), "menu có mục Đưa về góc màn hình")
    click(tray, win_tray.WM_LBUTTONUP)


def s2():
    check(pet.hidden and pet.root.state() == "withdrawn", "bấm trái vào biểu tượng: linh vật ẩn đi")
    check(pet.hook is None, "  khi ẩn: thôi nghe phím")
    check(tray._tip.endswith("đang ẩn"), f"  chú thích khi rê chuột: “{tray._tip}”")
    check("Hiện linh vật" in labels(), "  menu đổi thành Hiện linh vật")
    t = time.process_time(); pet._probe = (t, time.monotonic())


def s3():
    c0, w0 = pet._probe
    cpu = (time.process_time() - c0) / (time.monotonic() - w0) * 100
    check(cpu < 2, f"  khi ẩn: CPU {cpu:.2f}% của 1 lõi")
    click(tray, win_tray.WM_LBUTTONUP)


def s4():
    check(not pet.hidden and pet.root.state() == "normal", "bấm trái lần nữa: linh vật hiện lại")
    pet.st["x"], pet.st["y"] = 99999, 99999; pet.apply_runtime()
    pet.reset_position()
    sw, sh = pet.root.winfo_screenwidth(), pet.root.winfo_screenheight()
    x, y = pet.root.winfo_x(), pet.root.winfo_y()
    check(sw / 2 < x < sw and sh / 2 < y < sh, f"Đưa về góc màn hình: ({x}, {y}) trên màn hình {sw}x{sh}")
    pet.st["x"] = pet.st["y"] = 10; pet.apply_runtime()       # dời ra chỗ khác để thử menu khay
    threading.Thread(target=drive_menu, daemon=True).start()
    click(tray, win_tray.WM_RBUTTONUP)


u32 = ctypes.windll.user32
menu_seen = {}


def drive_menu():
    """Luồng phụ: chờ menu khay mở, ghi nhận, rồi chọn mục thứ 4 "Đưa về góc màn hình" bằng phím (Xuống x4, Enter)."""
    for _ in range(100):
        h = u32.FindWindowW("#32768", None)
        if h and u32.IsWindowVisible(h):
            menu_seen["hwnd"] = h
            menu_seen["fg"] = u32.GetForegroundWindow() == tray._hwnd
            time.sleep(0.2)
            for vk in (0x28, 0x28, 0x28, 0x28, 0x0D):
                u32.PostMessageW(h, 0x0100, vk, 0); time.sleep(0.08)
            return
        time.sleep(0.05)


def s5():
    check("hwnd" in menu_seen, "bấm phải vào biểu tượng: mở menu gốc của Windows")
    print("INFO   đưa cửa sổ khay lên trước: " + ("được" if menu_seen.get("fg") else
          "Windows từ chối với sự kiện giả lập (chỉ cú bấm thật mới được) — cần thử bằng tay"))
    check(not u32.IsWindowVisible(menu_seen.get("hwnd", 0)), "  chọn xong thì menu đóng")
    sw, sh = pet.root.winfo_screenwidth(), pet.root.winfo_screenheight()
    check(pet.st["x"] is not None and sw / 2 < pet.st["x"] < sw, "  chọn “Đưa về góc màn hình” từ menu khay: đã chạy")
    check(len(tray.menu) == 8 and tray.menu[0][1] == "Ẩn linh vật", f"  menu khay: {[m[1] for m in tray.menu if m]}")
    tray.events.put(("cmd", 9))      # như khi chọn "Thoát"


later(500, s1); later(400, s2); later(3000, s3); later(400, s4); later(2500, s5)
pet.root.after(0, run_steps)
pet.root.mainloop()
# Sau khi chọn "Thoát" từ khay, vòng lặp chính phải tự kết thúc.
check(pet.closed, "chọn “Thoát” từ menu khay: app đóng gọn")
time.sleep(0.3)
check(not icon_visible(hwnd), "  biểu tượng được gỡ khỏi khay (không để lại biểu tượng ma)")
print(f"{sum(ok)}/{len(ok)} đạt")
