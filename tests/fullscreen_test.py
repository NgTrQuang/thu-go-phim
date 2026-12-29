"""Kiểm thử tự ẩn khi có app toàn màn hình (Windows).

A. Logic (toàn màn hình giả lập): ẩn sau khoảng 1 giây, hiện lại khi thoát, không phá "ẩn bằng tay",
   tắt tuỳ chọn thì hiện lại ngay.
B. Bộ nhận biết thật: mở một cửa sổ toàn màn hình (tiến trình riêng, khoảng 2 giây, màn hình chớp đen)
   rồi xem fullscreen_on() có nhận ra không; sau khi đóng phải hết.
"""
import os, subprocess, sys, tempfile, time
APP_DIR = sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, APP_DIR)
import cho_go_phim as app
from platforms import win_fullscreen
app.SETTINGS_PATH = os.path.join(tempfile.mkdtemp(), "settings.json")


class FakeAudio:
    enabled = True; kind = None; app = ""; level = 0.0; beat = 0.0; extra = {}
    def start(self): pass
    def stop(self): pass


app.platforms.AudioWatcher = lambda **kw: FakeAudio()
app.platforms.Tray = None
ok = []
def check(c, l): ok.append(bool(c)); print(("PASS " if c else "FAIL ") + l)


# ---------- A. logic ----------
FS = {"on": False}
real_detector = app.platforms.fullscreen_on
app.platforms.fullscreen_on = lambda x, y: FS["on"]
pet = app.Pet()
pet.tick = lambda: None          # tự gọi từng bước
t = [time.monotonic()]


def poll(n=1):
    for _ in range(n):
        t[0] += app.FS_POLL
        pet.check_fullscreen(t[0])
    pet.root.update()


def state():
    return pet.root.state()


def run_a():
    poll()
    check(state() == "normal" and pet.hook is not None, "bình thường: linh vật hiện, đang nghe phím")
    FS["on"] = True; poll(1)
    check(state() == "normal", "vừa thấy toàn màn hình 0,5 giây: chưa ẩn (tránh nháy khi chuyển cửa sổ)")
    poll(1)
    check(state() == "withdrawn" and pet.auto_hidden, "toàn màn hình khoảng 1 giây: tự ẩn")
    check(pet.hook is None, "  khi tự ẩn: thôi nghe phím")
    FS["on"] = False; poll(1)
    check(state() == "normal" and not pet.auto_hidden and pet.hook is not None, "thoát toàn màn hình: hiện lại, nghe phím lại")
    pet.set_hidden(True); FS["on"] = True; poll(3); FS["on"] = False; poll(2)
    check(state() == "withdrawn" and pet.hidden, "đang ẩn bằng tay: thoát toàn màn hình vẫn giữ ẩn")
    pet.set_hidden(False)
    check(state() == "normal", "  bấm hiện lại: hiện")
    FS["on"] = True; poll(3)
    pet.st["beh"]["autohide"] = False; pet.apply_runtime(); pet.root.update()
    check(state() == "normal", "tắt “Tự ẩn” khi đang tự ẩn: hiện lại ngay")
    poll(3)
    check(state() == "normal", "  tắt “Tự ẩn”: có toàn màn hình cũng không ẩn")
    FS["on"] = False
    pet.quit()


pet.root.after(300, run_a)
pet.root.mainloop()

# ---------- B. bộ nhận biết thật ----------
CHILD = r'''
import ctypes, tkinter as tk
ctypes.windll.shcore.SetProcessDpiAwareness(1)
r = tk.Tk(); r.configure(bg="black"); r.attributes("-fullscreen", True); r.attributes("-topmost", True)
tk.Label(r, text="Kiểm thử: cửa sổ toàn màn hình (tự đóng sau 2 giây)", fg="white", bg="black",
         font=("Segoe UI", 20)).pack(expand=True)
r.after(100, r.focus_force); r.after(2000, r.destroy); r.mainloop()
'''
cx, cy = 960, 540
try:
    import ctypes
    cx, cy = ctypes.windll.user32.GetSystemMetrics(0) // 2, ctypes.windll.user32.GetSystemMetrics(1) // 2
except Exception:
    pass
check(real_detector(cx, cy) is False, "trước khi mở: không có app toàn màn hình")
child = subprocess.Popen([sys.executable, "-c", CHILD])
seen, fg_ok = False, False
end = time.monotonic() + 2.5
while time.monotonic() < end and child.poll() is None:
    hwnd = ctypes.windll.user32.GetForegroundWindow()
    pid = ctypes.c_ulong()
    ctypes.windll.user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
    fg_ok = fg_ok or pid.value == child.pid
    seen = seen or real_detector(cx, cy)
    time.sleep(0.1)
child.wait(5)
time.sleep(0.3)
if fg_ok:
    check(seen, "mở cửa sổ toàn màn hình thật: nhận ra")
else:
    print("INFO   Windows không cho cửa sổ thử lên trước (chống giành focus) — phần này cần thử bằng tay")
check(real_detector(cx, cy) is False, "đóng cửa sổ toàn màn hình: hết nhận")

# Cửa sổ phóng to bình thường (vẫn thấy thanh tác vụ) KHÔNG được tính là toàn màn hình.
MAXED = CHILD.replace('r.attributes("-fullscreen", True)', 'r.state("zoomed")').replace("toàn màn hình (tự", "phóng to (tự")
child = subprocess.Popen([sys.executable, "-c", MAXED])
seen, fg_ok = False, False
end = time.monotonic() + 2.5
while time.monotonic() < end and child.poll() is None:
    hwnd = ctypes.windll.user32.GetForegroundWindow()
    pid = ctypes.c_ulong()
    ctypes.windll.user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
    if pid.value == child.pid:
        fg_ok = True
        seen = seen or real_detector(cx, cy)
    time.sleep(0.1)
child.wait(5)
if fg_ok:
    check(not seen, "cửa sổ phóng to bình thường (maximize): KHÔNG bị tính là toàn màn hình")
else:
    print("INFO   không đưa được cửa sổ phóng to lên trước — phần này cần thử bằng tay")
print(f"{sum(ok)}/{len(ok)} đạt")
