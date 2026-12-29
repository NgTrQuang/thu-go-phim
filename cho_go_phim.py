"""Thú Gõ Phím: linh vật (chó, mèo, ngựa, rắn) nằm trên desktop, gõ phím, cầm chuột, nghe nhạc cùng bạn.

- Chỉ dùng thư viện chuẩn của Python (tkinter + ctypes), không cần cài gì thêm.
- Không có mã mạng nào. Ghi xuống đĩa: file cài đặt settings.json (Windows: %APPDATA%\\ChoGoPhim),
  và (chỉ khi bạn bật "Khởi động cùng Windows") một dòng trong registry HKCU\\...\\Run.
- Mọi phần phụ thuộc hệ điều hành nằm trong platforms/ (Windows đầy đủ, nơi khác chạy chế độ cơ bản).
- Chuột phải để mở menu, bấm đúp để mở "Tuỳ chỉnh"; kéo bằng chuột trái để di chuyển.
  Ctrl + lăn = phóng to/thu nhỏ, Shift + lăn = thân thon/mập, Ctrl + Shift + lăn = cỡ đầu.

File này là KHUNG CHUNG (bàn phím, chuột, tâm trạng, hiệu ứng, phụ kiện). Hình dáng từng con
nằm trong thư mục pets/ (dog.py, cat.py, horse.py, snake.py).
"""
import collections
import copy
import datetime
import json
import math
import os
import random
import time
import tkinter as tk
import types

import icon
import occasions
import platforms
import wellbeing
from keymap import key_name, key_pos
from pets import SPECIES
from pets.base import HP_BAND, INK, PINK, mix
from scene import scene_for

platforms.setup_process()

APP_NAME = "Thú Gõ Phím"
W, H = 340, 250
OX = 0           # dịch cả cảnh theo chiều ngang (nếu cần thêm lề)
NOTE_COLORS = ("#7b61ff", "#ff6b8b", "#2bb3a3", "#f59f00")

SCALES = {"Rất nhỏ": 50, "Nhỏ": 75, "Vừa": 100, "Lớn": 135, "Rất lớn": 175}
SCALE_MIN, SCALE_MAX = 25, 200
BODY_RANGE, HEAD_RANGE = (65, 120), (75, 110)
FRAME_BUSY, FRAME_IDLE = 50, 100   # ms giữa hai khung hình: 20 hình/giây khi bận, 10 khi rảnh
BROWSER_KINDS = {"music": "Nhạc", "video": "Video", "ignore": "Bỏ qua"}
MOOD_NAMES = {
    "idle": "Thư giãn", "sleep": "Đang ngủ", "work": "Làm việc", "music": "Nghe nhạc",
    "workmusic": "Vừa làm vừa nghe nhạc", "call": "Đang họp / gọi", "video": "Xem video",
}

SETTINGS_PATH = os.path.join(platforms.settings_dir(), "settings.json")
PER_PET_KEYS = ("look", "preset", "shape", "name", "custom_presets")  # lưu riêng cho từng linh vật


def species_defaults(key):
    sp = SPECIES[key]
    return dict(look=dict(sp.PRESETS[sp.DEFAULT_PRESET]), preset=sp.DEFAULT_PRESET,
                shape=dict(body=100, head=100), name=sp.DEFAULT_NAME, custom_presets={})


DEFAULTS = {
    "species": "dog",
    **species_defaults("dog"),
    "saved": {},  # cài đặt của các linh vật đang không dùng
    "acc": dict(collar=True, collar_color="#e03131", charm="bell", hp_color="#ff8fab",
                glasses="round", hat="none", hat_color="#4dabf7"),
    "fx": dict(labels=True, notes=True, hearts=True, sweat=True, combo=True, bubbles=True, bursts=True,
               opacity=100, fade_hover=False, scale=100),
    "beh": dict(sleep_after=60, combo_min=30, sweat_kps=6, fix_count=4, audio=True, browser="music",
                music_apps="", call_apps="", video_apps="", autostart=False, autohide=True),
    # Ngày lễ & giờ trong ngày. birthday: "dd/mm" hoặc trống. greeted: ngày đã chào (để chỉ chào 1 lần/ngày)
    "fun": dict(occasions=True, daytime=True, birthday="", greeted=""),
    # Nhắc nghỉ ngơi: số phút làm liên tục trước khi nhắc nghỉ, và khoảng cách giữa các lần nhắc uống nước
    "care": dict(break_on=True, break_min=50, water_on=False, water_min=60),
    "privacy": False,
    "topmost": True,
    "x": None,
    "y": None,
}
CTRL_VKS = {0x11, 0xA2, 0xA3}
VK_S, VK_Z, VK_BACK, VK_DELETE, VK_ENTER = 0x53, 0x5A, 0x08, 0x2E, 0x0D
MODIFIER_VKS = {0x10, 0x11, 0x12, 0x14, 0x5B, 0x5C, 0xA0, 0xA1, 0xA2, 0xA3, 0xA4, 0xA5}
FIX_WINDOW = 3.0      # giây: cửa sổ đếm số lần sửa
FS_POLL, FS_CONFIRM = 0.5, 2   # kiểm tra toàn màn hình mỗi 0,5 giây; ẩn khi thấy 2 lần liền (khoảng 1 giây)
FIX_HOLD = 0.6        # giây: giữ đè Backspace/Delete lâu hơn = đang xoá nhiều
CLEAN_KEYS = 12       # số phím gõ trơn tru sau khi sửa để khen "ổn rồi!"

# Bố cục (toạ độ gốc, sẽ nhân với hệ số phóng to S)
DOG_CX = 150      # tâm ngang của linh vật
# Bàn phím + chuột được đặt sao cho TÂM CỦA CẢ CỤM (từ mép trái tấm lót chuột
# đến mép phải bàn phím) trùng với tâm linh vật: (3 + 297) / 2 = 150.
KB_X0, KB_X1, KB_Y0, KB_Y1 = 87, 297, 178, 240
# Linh vật ngồi đối diện bạn nên bàn phím/chuột xoay 180°: phím cách sát người,
# trái-phải đảo ngược, chuột nằm bên tay PHẢI của linh vật (= bên trái màn hình).
MOUSE_PAD = (3, 178, 65, 240)
MOUSE_C = ((MOUSE_PAD[0] + MOUSE_PAD[2]) / 2, 207)
MOUSE_PAW = "L"  # tay nằm bên trái màn hình = tay phải của linh vật
SHOULDER = {"L": (112, 145), "R": (188, 145)}
REST = {"L": (112, 179), "R": (188, 179)}


def is_color(v):
    return isinstance(v, str) and len(v) == 7 and v[0] == "#" and all(ch in "0123456789abcdefABCDEF" for ch in v[1:])


# ---------- cài đặt ----------
def _clean(default, data):
    """Chỉ nhận các khoá đã biết, đúng kiểu dữ liệu; màu phải là #rrggbb."""
    out = dict(default)
    if isinstance(data, dict):
        for k, v in data.items():
            if k in out and type(v) is type(out[k]):
                if is_color(out[k]) and not is_color(v):
                    continue
                out[k] = v
    return out


def _clean_pet(key, data):
    d = species_defaults(key)
    if not isinstance(data, dict):
        return d
    sp = SPECIES[key]
    base = sp.PRESETS[sp.DEFAULT_PRESET]
    d["look"] = _clean(base, data.get("look"))
    if isinstance(data.get("preset"), str):
        d["preset"] = data["preset"]
    shape = data.get("shape") if isinstance(data.get("shape"), dict) else {}
    for k, (lo, hi) in (("body", BODY_RANGE), ("head", HEAD_RANGE)):
        v = shape.get(k, 100)
        if isinstance(v, (int, float)) and not isinstance(v, bool):
            d["shape"][k] = max(lo, min(hi, int(v)))
    if isinstance(data.get("name"), str):
        d["name"] = data["name"][:20]
    if isinstance(data.get("custom_presets"), dict):
        d["custom_presets"] = {str(n)[:20]: _clean(base, lk) for n, lk in data["custom_presets"].items()}
    return d


def load_settings():
    try:
        with open(SETTINGS_PATH, encoding="utf-8") as f:
            data = json.load(f)
        if not isinstance(data, dict):
            data = {}
    except Exception:
        data = {}
    # Chuyển từ các định dạng cũ
    dog = SPECIES["dog"]
    if "coat" in data and "look" not in data and data["coat"] in dog.PRESETS:
        data["look"], data["preset"] = dog.PRESETS[data["coat"]], data["coat"]
    if isinstance(data.get("size"), str):
        data.setdefault("fx", {})["scale"] = {"Nhỏ": 75, "Vừa": 100, "Lớn": 135}.get(data["size"], 100)
    for k in ("audio", "browser"):
        if k in data:
            data.setdefault("beh", {})[k] = data[k]

    key = data.get("species") if data.get("species") in SPECIES else "dog"
    s = {"species": key, **_clean_pet(key, data)}
    saved = data.get("saved") if isinstance(data.get("saved"), dict) else {}
    s["saved"] = {k: _clean_pet(k, v) for k, v in saved.items() if k in SPECIES and k != key}
    for sec in ("acc", "fx", "beh", "fun", "care"):
        s[sec] = _clean(DEFAULTS[sec], data.get(sec))
    if s["fun"]["birthday"] and not occasions.parse_birthday(s["fun"]["birthday"]):
        s["fun"]["birthday"] = ""
    for k in ("privacy", "topmost"):
        s[k] = data[k] if isinstance(data.get(k), bool) else DEFAULTS[k]
    for k in ("x", "y"):
        v = data.get(k)
        s[k] = v if isinstance(v, (int, float)) and not isinstance(v, bool) else None
    s["fx"]["scale"] = max(SCALE_MIN, min(SCALE_MAX, int(s["fx"]["scale"])))
    s["fx"]["opacity"] = max(30, min(100, int(s["fx"]["opacity"])))
    if s["beh"]["browser"] not in BROWSER_KINDS:
        s["beh"]["browser"] = "music"
    for k, (lo, hi) in CARE_RANGE.items():
        s["care"][k] = max(lo, min(hi, int(s["care"][k])))
    return s


CARE_RANGE = {"break_min": (15, 180), "water_min": (15, 240)}


def stats_path():
    """stats.json nằm cạnh settings.json (kiểm thử đổi SETTINGS_PATH là đổi luôn chỗ này)."""
    return os.path.join(os.path.dirname(SETTINGS_PATH), "stats.json")


def save_settings(s):
    try:
        os.makedirs(os.path.dirname(SETTINGS_PATH), exist_ok=True)
        with open(SETTINGS_PATH, "w", encoding="utf-8") as f:
            json.dump(s, f, ensure_ascii=False, indent=2)
    except Exception:
        pass


AUTOSTART_SUPPORTED = platforms.set_autostart is not None


def set_autostart(on):
    """Bật/tắt khởi động cùng máy. Trả về False nếu không làm được hoặc hệ điều hành chưa hỗ trợ."""
    if not AUTOSTART_SUPPORTED:
        return False
    return platforms.set_autostart(on, os.path.abspath(__file__))


def parse_apps(text):
    out = set()
    for part in text.replace(";", ",").split(","):
        p = platforms.normalize_app(part)
        if p:
            out.add(p)
    return out


def key_xy(vk):
    col, row = key_pos(vk)
    x = KB_X1 - 14 - col * (KB_X1 - KB_X0 - 28)   # đảo trái-phải
    y = KB_Y0 + 9 + (4 - row) * 11                 # hàng phím cách lên trên, sát người
    return x, y


class Pet:
    def __init__(self):
        self.st = load_settings()
        self.root = tk.Tk()
        self.root.title(APP_NAME)
        self.root.overrideredirect(True)
        self.bg = platforms.setup_window(self.root)
        self.dpi = self.root.winfo_fpixels("1i") / 96.0
        self.c = tk.Canvas(self.root, bg=self.bg, highlightthickness=0, bd=0)
        self.c.pack(fill="both", expand=True)
        self.S = 1.0
        self.cur_alpha = None

        self.hook = None
        self.settings_win = None
        self.stats_win = None
        self.stats = wellbeing.Stats(stats_path())
        self.care = wellbeing.BreakTimer(time.monotonic())
        self.last_care = time.monotonic()
        self.reminder = None         # "break" / "water" khi bong bóng đang là lời nhắc
        self.stretch_until = self.water_until = 0.0
        self.v_snooze = tk.BooleanVar()
        self.force_mood = None
        self.force_occasion = None   # xem thử dịp / giờ trong ngày (từ cửa sổ Tuỳ chỉnh)
        self.occ = self.dayt = None
        self.next_fun, self.next_late_nag, self.next_yawn, self.lunch_said = 0.0, 0.0, 0.0, ""
        self.paused = tk.BooleanVar(value=False)
        self.v_species = tk.StringVar()
        self.v_preset = tk.StringVar()
        self.v_scale = tk.IntVar()
        self.v_privacy = tk.BooleanVar()
        self.v_topmost = tk.BooleanVar()
        self.v_audio = tk.BooleanVar()
        self.v_browser = tk.StringVar()

        now = time.monotonic()
        self.held = set()            # phím đang giữ (để nhận Ctrl+S)
        self.key_times = collections.deque()
        self.fix_times = collections.deque()   # thời điểm các lần sửa (Backspace, Delete, Ctrl+Z...)
        self.last_ptr = self.root.winfo_pointerxy()
        self.last_input = self.last_work = now
        self.hook_error = None
        self.mood = "idle"
        self.tag = None
        self.reset_transient(now)

        self.audio = platforms.AudioWatcher(browser_kind=lambda: self.st["beh"]["browser"])
        self.hidden = False          # người dùng tự ẩn (bấm biểu tượng khay / menu)
        self.auto_hidden = False     # tạm ẩn vì có app toàn màn hình
        self.fs_hits, self.next_fs = 0, 0.0
        self.v_autohide = tk.BooleanVar()
        self.closed = False
        icon_rows = icon.pixels(32)
        self.icon_img = icon.photo(self.root, 32, icon_rows)
        self.root.iconphoto(True, self.icon_img)   # biểu tượng cho cửa sổ Tuỳ chỉnh, hộp thoại
        self.tray = None
        if platforms.Tray:
            tray = platforms.Tray(icon_rows, APP_NAME)
            if tray.start():
                self.tray = tray
        self.apply_runtime()
        self.audio.start()

        self.c.bind("<ButtonPress-1>", self.drag_start)
        self.c.bind("<B1-Motion>", self.drag_move)
        self.c.bind("<ButtonRelease-1>", lambda e: self.save_pos())
        self.c.bind("<Double-Button-1>", lambda e: self.open_settings())
        for ev in platforms.RIGHT_CLICK:
            self.c.bind(ev, self.popup_menu)
        # Ctrl + lăn = phóng to/thu nhỏ, Shift + lăn = thân thon/mập, Ctrl + Shift + lăn = cỡ đầu
        # (chỉ khi con trỏ nằm trên linh vật). Linux báo lăn chuột bằng nút 4/5 thay vì <MouseWheel>.
        wheel = {"Control": self.on_zoom_wheel,
                 "Shift": lambda e: self.on_shape_wheel(e, "body", "Thân", BODY_RANGE),
                 "Control-Shift": lambda e: self.on_shape_wheel(e, "head", "Đầu", HEAD_RANGE)}
        for mod, fn in wheel.items():
            self.c.bind(f"<{mod}-MouseWheel>", fn)
            for btn, d in ((4, 120), (5, -120)):
                self.c.bind(f"<{mod}-Button-{btn}>", lambda e, fn=fn, d=d: (setattr(e, "delta", d), fn(e)))
        self.root.protocol("WM_DELETE_WINDOW", self.quit)

        self.start_hook()
        self.tick()

    def reset_transient(self, now=None):
        """Xoá các trạng thái hoạt hình đang dở (khi khởi động hoặc đổi linh vật)."""
        now = now or time.monotonic()
        self.paws = {s: dict(vk=None, held=False, down_until=0.0, lift_until=0.0, target=REST[s]) for s in "LR"}
        self.pressed = {}            # vk -> [x, y, held, until]
        self.labels = []             # [text, x, y, born]
        self.hearts = []             # [x, born]
        self.notes = []              # [x, born, char, color]
        self.bursts = []             # [x, y, born]  hiệu ứng "bụp" khi Enter
        self.combo, self.last_key = 0, 0.0
        self.bubble = None           # (text, until)
        self.thumb_until = self.scratch_until = self.nod_until = 0.0
        self.hold_fix = None
        self.recover_until = 0.0
        self.clean_keys = 0
        self.mouse_off = [0.0, 0.0]
        self.mouse_until = 0.0
        self.pet_until = 0.0
        self.next_heart = self.next_pet_say = 0.0
        self.next_blink = now + 3
        self.next_vibe = now + 8
        self.next_shh = now + 3
        self.seen_beat = self.cur_beat = 0.0
        self.next_note = 0.0

    @property
    def sp(self):
        return SPECIES[self.st["species"]]

    @property
    def look(self):
        return self.st["look"]

    # ---------- áp dụng cài đặt ----------
    def apply_runtime(self):
        """Áp các cài đặt cần thao tác (kích thước, độ mờ, trên cùng, âm thanh, menu)."""
        st = self.st
        self.S = st["fx"]["scale"] / 100 * self.dpi
        w, h = int(W * self.S), int(H * self.S)
        if st["x"] is None:
            sw, sh = self.root.winfo_screenwidth(), self.root.winfo_screenheight()
            st["x"], st["y"] = sw - w - 40, sh - h - 80
        # Giữ cửa sổ trong màn hình (ví dụ khi kích thước thay đổi)
        sw, sh = self.root.winfo_vrootwidth(), self.root.winfo_vrootheight()
        st["x"] = max(0, min(int(st["x"]), sw - w))
        st["y"] = max(0, min(int(st["y"]), sh - h))
        self.root.geometry(f"{w}x{h}+{int(st['x'])}+{int(st['y'])}")
        self.root.attributes("-topmost", st["topmost"])
        self.cur_alpha = None
        self.audio.enabled = st["beh"]["audio"]
        self.audio.extra = {"music": parse_apps(st["beh"]["music_apps"]),
                            "call": parse_apps(st["beh"]["call_apps"]),
                            "video": parse_apps(st["beh"]["video_apps"])}
        self.v_species.set(st["species"])
        self.v_preset.set(st["preset"])
        self.v_scale.set(st["fx"]["scale"])
        self.v_privacy.set(st["privacy"])
        self.v_topmost.set(st["topmost"])
        self.v_audio.set(st["beh"]["audio"])
        self.v_browser.set(st["beh"]["browser"])
        self.v_autohide.set(st["beh"]["autohide"])
        if not st["beh"]["autohide"] and self.auto_hidden:
            self.set_auto_hidden(False)
        self.build_menu()

    def all_presets(self):
        return {**self.sp.PRESETS, **self.st["custom_presets"]}

    def build_menu(self):
        m = tk.Menu(self.root, tearoff=0)
        m.add_command(label="", state="disabled")  # dòng trạng thái, cập nhật khi mở menu
        if platforms.NOTE:
            m.add_command(label=platforms.NOTE, state="disabled")
        m.add_separator()
        m.add_command(label="Tuỳ chỉnh…", command=self.open_settings)
        m.add_command(label="Hôm nay…", command=self.open_stats)
        m.add_checkbutton(label="Tạm tắt nhắc nghỉ 1 giờ", variable=self.v_snooze, command=self.on_snooze)
        species = tk.Menu(m, tearoff=0)
        for key, mod in SPECIES.items():
            species.add_radiobutton(label=mod.NAME, variable=self.v_species, value=key,
                                    command=lambda k=key: self.switch_species(k))
        coat = tk.Menu(m, tearoff=0)
        for i, name in enumerate(self.all_presets()):
            if i == len(self.sp.PRESETS) and self.st["custom_presets"]:
                coat.add_separator()
            coat.add_radiobutton(label=name, variable=self.v_preset, value=name,
                                 command=lambda n=name: self.apply_preset(n))
        size = tk.Menu(m, tearoff=0)
        for name, val in SCALES.items():
            size.add_radiobutton(label=f"{name} ({val}%)", variable=self.v_scale, value=val, command=self.on_menu)
        browser = tk.Menu(m, tearoff=0)
        for key, label in BROWSER_KINDS.items():
            browser.add_radiobutton(label=label, variable=self.v_browser, value=key, command=self.on_menu)
        m.add_cascade(label="Đổi linh vật", menu=species)
        m.add_cascade(label="Đổi mẫu màu", menu=coat)
        m.add_cascade(label="Kích thước", menu=size)
        if platforms.FULL:
            m.add_checkbutton(label="Nhận biết nhạc / họp / video", variable=self.v_audio, command=self.on_menu)
            m.add_cascade(label="Trình duyệt phát tiếng được tính là", menu=browser)
            m.add_checkbutton(label="Chế độ riêng tư (ẩn tên phím)", variable=self.v_privacy, command=self.on_menu)
            m.add_checkbutton(label="Tạm dừng theo dõi phím", variable=self.paused, command=self.on_pause)
        m.add_checkbutton(label="Luôn nằm trên cùng", variable=self.v_topmost, command=self.on_menu)
        if platforms.fullscreen_on:
            m.add_checkbutton(label="Tự ẩn khi có app toàn màn hình", variable=self.v_autohide, command=self.on_menu)
        m.add_separator()
        if self.tray:
            m.add_command(label="Hiện linh vật" if self.hidden else "Ẩn linh vật (bấm biểu tượng ở khay để hiện lại)",
                          command=self.toggle_hidden)
        m.add_command(label="Đưa về góc màn hình", command=self.reset_position)
        m.add_command(label="Thoát", command=self.quit)
        self.menu = m

    # ---------- ẩn / hiện, biểu tượng khay ----------
    def toggle_hidden(self):
        self.set_hidden(not self.hidden)

    def set_hidden(self, hidden):
        """Ẩn: thôi vẽ và thôi nghe phím (gần như không tốn CPU). Hiện lại từ biểu tượng khay."""
        if hidden == self.hidden:
            return
        self.hidden = hidden
        self.apply_visibility()
        self.build_menu()

    def set_auto_hidden(self, on):
        if on != self.auto_hidden:
            self.auto_hidden = on
            self.apply_visibility()

    @property
    def invisible(self):
        return self.hidden or self.auto_hidden

    def apply_visibility(self):
        shown = self.root.state() != "withdrawn"
        if self.invisible and shown:
            self.root.withdraw()
            self.stop_hook()
            self.held.clear()
        elif not self.invisible and not shown:
            self.root.deiconify()
            self.root.attributes("-topmost", self.st["topmost"])
            if not self.paused.get():
                self.start_hook()
            self.reset_transient()

    def check_fullscreen(self, now):
        """Tự ẩn khi có app toàn màn hình trên cùng màn hình với linh vật, hiện lại khi thoát."""
        if not platforms.fullscreen_on or not self.st["beh"]["autohide"] or now < self.next_fs:
            return
        self.next_fs = now + FS_POLL
        w, h = int(W * self.S), int(H * self.S)
        try:
            fs = platforms.fullscreen_on(self.st["x"] + w / 2, self.st["y"] + h / 2)
        except Exception:
            fs = False
        self.fs_hits = self.fs_hits + 1 if fs else 0
        if fs and self.fs_hits >= FS_CONFIRM:
            self.set_auto_hidden(True)
        elif not fs:
            self.set_auto_hidden(False)

    def reset_position(self):
        self.st["x"] = self.st["y"] = None
        self.set_hidden(False)
        self.apply_runtime()
        save_settings(self.st)

    @property
    def tray_actions(self):
        def pause():
            self.paused.set(not self.paused.get())
            if not self.invisible:
                self.on_pause()
        return {1: self.toggle_hidden, 2: lambda: (self.set_hidden(False), self.open_settings()),
                3: self.reset_position, 4: pause, 5: self.open_stats, 9: self.quit}

    def process_tray(self):
        if not self.tray:
            return
        q = self.tray.events
        while not q.empty():
            ev = q.get_nowait()
            if ev[0] == "left":
                self.toggle_hidden()
            elif ev[0] == "show":
                self.set_hidden(False)
                self.root.lift()
            elif ev[0] == "cmd" and ev[1] in self.tray_actions:
                self.tray_actions[ev[1]]()
        self.tray.menu = [
            (1, "Hiện linh vật" if self.hidden else "Ẩn linh vật", False, True, True),
            (2, "Tuỳ chỉnh…", False, True, False),
            (5, "Hôm nay…", False, True, False),
            (3, "Đưa về góc màn hình", False, True, False),
            None,
            (4, "Tạm dừng theo dõi phím", self.paused.get(), bool(platforms.KeyHook), False),
            None,
            (9, "Thoát", False, True, False),
        ]
        name = self.st["name"] or self.sp.DEFAULT_NAME
        state = ("đang ẩn" if self.hidden else "tạm ẩn (có app toàn màn hình)" if self.auto_hidden
                 else MOOD_NAMES[self.mood].lower())
        self.tray.set_tip(f"{APP_NAME} – {name}: {state}")

    def popup_menu(self, e):
        self.show_menu(e.x_root, e.y_root)

    def show_menu(self, x, y):
        label = f"{self.st['name'] or self.sp.DEFAULT_NAME} đang: {MOOD_NAMES[self.mood]}"
        if self.audio.kind and self.audio.app and not self.force_mood:
            label += f"  ({os.path.splitext(self.audio.app)[0]})"
        self.menu.entryconfig(0, label=label)
        self.v_snooze.set(self.care.snoozed(time.monotonic()))
        self.menu.tk_popup(x, y)

    def on_snooze(self):
        if self.v_snooze.get():
            self.care.snooze(time.monotonic())
            self.say("ok, 1 tiếng nữa nhắc nhé", 2)
        else:
            self.care.unsnooze()

    def open_stats(self):
        self.set_hidden(False)
        if self.stats_win:
            self.stats_win.win.deiconify()
            self.stats_win.win.lift()
            return
        from stats_window import StatsWindow
        self.stats_win = StatsWindow(self)

    def switch_species(self, key):
        """Đổi linh vật. Mỗi con giữ riêng màu, mẫu, vóc dáng, tên của nó."""
        st = self.st
        if key == st["species"] or key not in SPECIES:
            return
        st["saved"][st["species"]] = copy.deepcopy({k: st[k] for k in PER_PET_KEYS})
        new = st["saved"].pop(key, None) or species_defaults(key)
        st.update(copy.deepcopy(new))
        st["species"] = key
        self.reset_transient()
        self.apply_runtime()
        save_settings(st)
        if self.settings_win:
            self.settings_win.reload()

    def apply_preset(self, name):
        look = self.all_presets().get(name)
        if look:
            self.st["look"] = dict(look)
            self.st["preset"] = name
            save_settings(self.st)
            if self.settings_win:
                self.settings_win.reload()

    def on_menu(self):
        st = self.st
        st["fx"]["scale"] = self.v_scale.get()
        st["privacy"] = self.v_privacy.get()
        st["topmost"] = self.v_topmost.get()
        st["beh"]["audio"] = self.v_audio.get()
        st["beh"]["autohide"] = self.v_autohide.get()
        st["beh"]["browser"] = self.v_browser.get()
        self.apply_runtime()
        save_settings(st)
        if self.settings_win:
            self.settings_win.reload()

    def on_zoom_wheel(self, e):
        fx = self.st["fx"]
        new = max(SCALE_MIN, min(SCALE_MAX, fx["scale"] + (5 if e.delta > 0 else -5)))
        if new != fx["scale"]:
            fx["scale"] = new
            self.apply_runtime()
            save_settings(self.st)
            if self.settings_win:
                self.settings_win.reload()
        self.bubble = (f"{new}%", time.monotonic() + 0.8)

    def on_shape_wheel(self, e, key, label, rng):
        shape = self.st["shape"]
        new = max(rng[0], min(rng[1], shape[key] + (5 if e.delta > 0 else -5)))
        if new != shape[key]:
            shape[key] = new
            save_settings(self.st)
            if self.settings_win:
                self.settings_win.reload()
        self.bubble = (f"{label} {new}%", time.monotonic() + 0.8)

    def open_settings(self):
        if self.settings_win:
            self.settings_win.win.deiconify()
            self.settings_win.win.lift()
            return
        from settings_window import SettingsWindow
        self.settings_win = SettingsWindow(self)

    def on_pause(self):
        if self.paused.get():
            self.stop_hook()
            for p in self.paws.values():
                p.update(vk=None, held=False)
            self.pressed.clear()
            self.held.clear()
        else:
            self.start_hook()

    def start_hook(self):
        if platforms.KeyHook and self.hook is None:
            self.hook = platforms.KeyHook()
            self.hook.start()

    def stop_hook(self):
        if self.hook:
            self.hook.stop()
            self.hook = None

    def drag_start(self, e):
        self._drag = (e.x_root - self.root.winfo_x(), e.y_root - self.root.winfo_y())
        if self.reminder and self.bubble:        # bấm vào linh vật khi đang nhắc = "biết rồi"
            self.care.dismiss(self.reminder)
            self.reminder = None
            self.say("👍", 0.8)

    def drag_move(self, e):
        x, y = e.x_root - self._drag[0], e.y_root - self._drag[1]
        self.root.geometry(f"+{x}+{y}")
        self.st["x"], self.st["y"] = x, y

    def save_pos(self):
        save_settings(self.st)

    def quit(self):
        if self.closed:
            return
        self.closed = True
        if self.tray:
            self.tray.stop()
        self.stop_hook()
        self.audio.stop()
        if self.settings_win:
            self.settings_win.cancel(close=True)
        save_settings(self.st)
        self.stats.save()
        self.root.destroy()

    def say(self, text, secs=1.6):
        if self.st["fx"]["bubbles"] and text:
            self.bubble = (text, time.monotonic() + secs)

    # ---------- xử lý input ----------
    def process_keys(self, now):
        if not self.hook:
            return
        q = self.hook.events
        while not q.empty():
            kind, vk, scan, flags = q.get_nowait()
            if kind == "error":
                self.hook_error = vk
                continue
            self.last_input = self.last_work = now
            if kind == "down":
                self.on_key_down(now, vk, scan, flags)
            else:
                self.held.discard(vk)
                for p in self.paws.values():
                    if p["vk"] == vk:
                        p["held"] = False
                        p["lift_until"] = max(p["down_until"], now) + 0.12
                if vk in self.pressed:
                    self.pressed[vk][2] = False

    def on_key_down(self, now, vk, scan, flags):
        fx = self.st["fx"]
        self.held.add(vk)
        x, y = key_xy(vk)
        side = "L" if x < DOG_CX else "R"
        hold = 0.18 if vk == VK_ENTER else 0.09
        self.paws[side].update(vk=vk, held=True, down_until=now + hold, target=(x, y - 9))
        self.pressed[vk] = [x, y, True, now + 0.12]

        # tốc độ gõ & combo
        self.key_times.append(now)
        while self.key_times and now - self.key_times[0] > 3:
            self.key_times.popleft()
        self.combo = self.combo + 1 if now - self.last_key < 1.2 else 1
        self.last_key = now
        self.stats.add("keys")
        self.stats.top("best_combo", self.combo)
        if fx["combo"] and self.combo >= 50 and self.combo % 50 == 0:
            self.say(self.sp.COMBO_TEXT, 1.2)

        if self.st["privacy"]:
            return
        if fx["labels"]:
            self.labels.append([key_name(vk, scan, flags, platforms.key_name_fallback), x, y - 22, now])
            del self.labels[:-8]
        # Phím đặc biệt
        ctrl = bool(self.held & CTRL_VKS)
        if vk == VK_S and ctrl:
            self.thumb_until = now + 1.3
            self.say("✔ Đã lưu!")
        elif vk == VK_ENTER and fx["bursts"]:
            self.bursts.append([x, y, now])
        # "Gõ sai": chỉ đếm các phím dùng để sửa, KHÔNG đọc nội dung bạn gõ.
        # Backspace, Delete, Ctrl+Backspace (Ctrl đang giữ + Backspace) và Ctrl+Z đều tính là 1 lần sửa.
        if vk in (VK_BACK, VK_DELETE) or (vk == VK_Z and ctrl):
            self.hold_fix = (vk, now) if vk != VK_Z else None
            self.add_fix(now)
        elif vk not in MODIFIER_VKS and not ctrl:
            self.clean_key(now)

    def add_fix(self, now):
        self.clean_keys = 0
        self.fix_times.append(now)
        while self.fix_times and now - self.fix_times[0] > FIX_WINDOW:
            self.fix_times.popleft()
        if len(self.fix_times) >= self.st["beh"]["fix_count"]:
            self.trigger_fix(now)

    def trigger_fix(self, now):
        self.fix_times.clear()
        self.hold_fix = None
        if now >= self.scratch_until:  # đang gãi rồi thì gãi thêm, không nói lại
            self.say(self.sp.FIX_TEXT)
        self.scratch_until = now + 1.5
        self.recover_until = now + 30
        self.clean_keys = 0

    def clean_key(self, now):
        if now < self.recover_until:
            self.clean_keys += 1
            if self.clean_keys >= CLEAN_KEYS:
                self.recover_until = 0.0
                self.nod_until = now + 0.9
                self.say(self.sp.OK_TEXT)

    def check_hold_fix(self, now):
        """Giữ đè Backspace/Delete quá FIX_HOLD giây = đang xoá nhiều."""
        if self.hold_fix:
            vk, t = self.hold_fix
            if vk not in self.held:
                self.hold_fix = None
            elif now - t > FIX_HOLD and not self.st["privacy"]:
                self.trigger_fix(now)

    def head_hit(self, wx, wy):
        sp = self.sp
        hs = self.st["shape"]["head"] / 100
        hx0, hy0, hx1, hy1 = sp.HEAD
        ny = sp.NECK[1]
        cx, cy = (hx0 + hx1) / 2, ny - (ny - (hy0 + hy1) / 2) * hs
        rx, ry = (hx1 - hx0) / 2 * hs, (hy1 - hy0) / 2 * hs
        return ((wx - cx) / rx) ** 2 + ((wy - cy) / ry) ** 2 <= 1.15

    def process_pointer(self, now):
        px, py = self.root.winfo_pointerxy()
        # Mờ đi khi rê chuột qua (nếu bật)
        fx = self.st["fx"]
        alpha = fx["opacity"] / 100
        if fx["fade_hover"]:
            rx, ry = self.root.winfo_rootx(), self.root.winfo_rooty()
            if rx <= px < rx + self.root.winfo_width() and ry <= py < ry + self.root.winfo_height():
                alpha = min(alpha, 0.3)
        if alpha != self.cur_alpha:
            self.root.attributes("-alpha", alpha)
            self.cur_alpha = alpha
        if self.paused.get():
            return
        dx, dy = px - self.last_ptr[0], py - self.last_ptr[1]
        self.last_ptr = (px, py)
        if abs(dx) + abs(dy) > 1:
            self.last_input = self.last_work = now
            self.mouse_until = now + 0.9
            for i, d in enumerate((dx, dy)):
                # xoay 180°: bạn đẩy chuột sang phải thì linh vật (ngồi đối diện) đẩy sang trái màn hình
                self.mouse_off[i] = max(-10, min(10, self.mouse_off[i] - d * 0.06))
            # Vuốt chuột qua đầu = xoa đầu
            wx = (px - self.root.winfo_rootx()) / self.S - OX
            wy = (py - self.root.winfo_rooty()) / self.S
            if self.head_hit(wx, wy):
                if now >= self.pet_until + 1.5:   # một lần xoa = một lượt vuốt liền nhau
                    self.stats.add("pets")
                self.pet_until = now + 0.7
                if self.mood != "call":
                    if now >= self.next_heart and fx["hearts"]:
                        self.hearts.append([random.uniform(105, 195), now])
                        self.next_heart = now + 0.35
                    if now >= self.next_pet_say:
                        self.say(self.sp.PET_TEXT, 1.2)
                        self.next_pet_say = now + 6
        else:
            self.mouse_off = [v * 0.94 for v in self.mouse_off]

    def update_fun(self, now):
        """Dịp đặc biệt hôm nay, giờ trong ngày, lời chào (mỗi ngày một lần) và nhắc khi thức khuya."""
        fun = self.st["fun"]
        force = self.force_occasion
        if force or now >= self.next_fun:
            self.next_fun = now + 30
            today = datetime.datetime.now()
            if force:
                self.occ = force if force in occasions.NAMES else None
                self.dayt = force if force in occasions.DAYTIME_NAMES else None
            else:
                self.occ = occasions.occasion(today.date(), fun["birthday"]) if fun["occasions"] else None
                self.dayt = occasions.daytime(today) if fun["daytime"] else None
        if force or now - self.last_input > 2:
            return                                   # chỉ nói khi bạn đang dùng máy
        day = datetime.date.today().isoformat()
        if fun["greeted"] != day:
            fun["greeted"] = day
            greet = occasions.GREETINGS.get(self.occ or self.dayt or "")
            if greet:
                self.say(greet, 4)
            save_settings(self.st)
        elif self.dayt == "lunch" and self.lunch_said != day:
            self.lunch_said = day
            self.say("ăn trưa chưa? 🍱", 3)
        elif self.dayt == "late":
            if now - self.last_work < 3 and now >= self.next_late_nag:
                self.next_late_nag = now + 1800      # tối đa 1 lần / 30 phút
                self.say("khuya rồi, ngủ đi~ 🌙", 4)
            elif now >= self.next_yawn and not self.bubble:
                self.next_yawn = now + random.uniform(150, 300)
                self.say("oáp~", 1.4)

    def update_care(self, now):
        """Thống kê trong ngày và nhắc nghỉ / uống nước."""
        dt = min(1.0, max(0.0, now - self.last_care))
        self.last_care = now
        if now - self.last_work < 30:           # dừng tay dưới 30 giây vẫn tính là đang làm
            self.stats.add("work_s", dt)
        if self.st["beh"]["audio"] and self.audio.kind == "music":
            self.stats.add("music_s", dt)
        self.stats.maybe_save(now)
        quiet = self.mood == "call" or bool(self.force_mood or self.force_occasion)
        for ev in self.care.update(now, now - self.last_work < 2, quiet, self.st["care"]):
            if ev == "rested":
                self.stats.add("breaks")
            elif ev == "break":
                self.stretch_until = now + 4
                self.say("đứng dậy đi lại chút nhé 🙆", 8)
                self.reminder = "break"
            elif ev == "water":
                self.water_until = now + 60
                self.say("uống nước đi~ 💧", 8)
                self.reminder = "water"

    def update_mood(self, now):
        beh, fx = self.st["beh"], self.st["fx"]
        working = now - self.last_work < 3
        kind = self.audio.kind if beh["audio"] else None
        if self.force_mood:
            mood = self.force_mood
            self.cur_beat = now - (now % 0.5)  # nhịp giả 120 BPM để xem thử
        else:
            self.cur_beat = self.audio.beat
            if kind == "call":
                mood = "call"
            elif kind and working:
                mood = "workmusic"
            elif kind == "music":
                mood = "music"
            elif kind == "video":
                mood = "video"
            elif working:
                mood = "work"
            elif now - self.last_input > beh["sleep_after"]:
                mood = "sleep"
            else:
                mood = "idle"
        self.mood = mood

        # Nốt nhạc: theo nhịp, hoặc đều đặn nếu nhạc êm không bắt được nhịp
        if mood in ("music", "workmusic"):
            new_beat = self.cur_beat != self.seen_beat
            self.seen_beat = self.cur_beat
            chance = 1.0 if mood == "music" else 0.4
            if fx["notes"] and ((new_beat and random.random() < chance) or now > self.next_note):
                x = random.choice((random.uniform(60, 80), random.uniform(222, 242)))
                self.notes.append([x, now, random.choice("♪♫"), random.choice(NOTE_COLORS)])
                self.next_note = now + (1.2 if mood == "music" else 2.5)
                del self.notes[:-10]
            if mood == "workmusic" and now > self.next_vibe:
                self.say("♪ vibing~", 2.5)
                self.next_vibe = now + random.uniform(20, 35)
        if mood == "call" and now > self.next_shh and not self.held:
            self.say("suỵt... đang họp", 2.0)
            self.next_shh = now + random.uniform(15, 25)

    # ---------- vòng lặp ----------
    def tick(self):
        now = time.monotonic()
        self.process_tray()
        if self.closed:                      # vừa chọn "Thoát" từ khay
            return
        self.check_fullscreen(now)
        if self.invisible:                      # đang ẩn: chỉ chờ lệnh từ biểu tượng khay
            if self.settings_win:
                self.settings_win.render(now)
            self.root.after(FRAME_BUSY if self.settings_win else 250, self.tick)
            return
        self.process_keys(now)
        self.check_hold_fix(now)
        self.process_pointer(now)
        self.update_mood(now)
        self.update_fun(now)
        self.update_care(now)
        self.labels = [l for l in self.labels if now - l[3] < 0.8]
        self.hearts = [h for h in self.hearts if now - h[1] < 1.2]
        self.notes = [n for n in self.notes if now - n[1] < 1.8]
        self.bursts = [b for b in self.bursts if now - b[2] < 0.4]
        self.pressed = {k: v for k, v in self.pressed.items() if v[2] or now < v[3]}
        if self.bubble and now > self.bubble[1]:
            self.bubble = None
            self.reminder = None
        if now - self.last_key > 1.2:
            self.combo = 0
        if now > self.next_blink + 0.16:
            self.next_blink = now + random.uniform(2.5, 6)
        self.draw(now)
        if self.settings_win:
            self.settings_win.render(now)
        busy = (self.mood not in ("idle", "sleep") or self.labels or self.hearts or self.bubble
                or self.settings_win)
        self.root.after(FRAME_BUSY if busy else FRAME_IDLE, self.tick)

    # ---------- hàm vẽ cơ bản (toạ độ gốc, tự nhân hệ số S) ----------
    def k(self, kw):
        if "width" in kw:
            kw["width"] = max(1, kw["width"] * self.S)
        if self.tag:
            kw.setdefault("tags", self.tag)
        return kw

    def oval(self, x0, y0, x1, y1, **kw):
        s = self.S
        self.c.create_oval(x0 * s, y0 * s, x1 * s, y1 * s, **self.k(kw))

    def line(self, *pts, **kw):
        self.c.create_line(*[v * self.S for v in pts], **self.k(kw))

    def poly(self, *pts, **kw):
        self.c.create_polygon(*[v * self.S for v in pts], **self.k(kw))

    def rect(self, x0, y0, x1, y1, **kw):
        s = self.S
        self.c.create_rectangle(x0 * s, y0 * s, x1 * s, y1 * s, **self.k(kw))

    def rrect(self, x0, y0, x1, y1, r, **kw):
        pts = [x0 + r, y0, x1 - r, y0, x1, y0, x1, y0 + r, x1, y1 - r, x1, y1,
               x1 - r, y1, x0 + r, y1, x0, y1, x0, y1 - r, x0, y0 + r, x0, y0]
        self.poly(*pts, smooth=True, **kw)

    def text(self, x, y, t, size, **kw):
        s = self.S
        self.c.create_text(x * s, y * s, text=t, font=("Segoe UI", -max(1, int(size * s)), "bold"), **self.k(kw))

    def draw_to(self, canvas, scale, now):
        """Vẽ lên một canvas khác (dùng cho khung xem trước trong cửa sổ Tuỳ chỉnh)."""
        saved = self.c, self.S
        self.c, self.S = canvas, scale
        try:
            self.draw(now)
        finally:
            self.c, self.S = saved

    # ---------- hàm vẽ dùng chung cho các linh vật ----------
    def mouse_center(self):
        return MOUSE_C[0] + self.mouse_off[0], MOUSE_C[1] + self.mouse_off[1]

    def strike_target(self, now):
        """Phím đang được gõ gần nhất (cho linh vật không có tay, như rắn)."""
        best = None
        for p in self.paws.values():
            if (p["held"] or now < p["down_until"]) and (best is None or p["down_until"] > best["down_until"]):
                best = p
        return best["target"] if best else None

    def paw_pos(self, side, now):
        p, sp = self.paws[side], self.sp
        if p["held"] or now < p["down_until"]:
            return p["target"], True
        if now < p["lift_until"]:
            x, y = p["target"]
            return (x, y - 16), False
        # Giơ ngón cái bằng tay trái màn hình, gãi đầu bằng tay phải màn hình
        # (phím S và Backspace nằm ở hai bên khác nhau sau khi xoay bàn phím).
        if now < self.stretch_until:            # vươn vai: hai tay giơ cao hai bên đầu
            wob = math.sin(now * 5) * 3
            return ((64 - wob, 40) if side == "L" else (236 + wob, 40)), False
        if side == "L" and now < self.thumb_until:
            return (62, 78 + math.sin(now * 10) * 2), False
        if side == "R" and now < self.scratch_until:
            if hasattr(sp, "scratch_pos"):
                return sp.scratch_pos(now)
            return (196 + math.sin(now * 28) * 7, 36), False
        if side == "L" and self.mood == "call" and sp.SHH_POS:
            return sp.SHH_POS, False
        if self.mood == "video":
            return ((126, 168) if side == "L" else (174, 168)), True
        if side == MOUSE_PAW and now < self.mouse_until:
            mx, my = self.mouse_center()
            return (mx, my - 14), True
        bw = self.st["shape"]["body"] / 100
        return (DOG_CX + (REST[side][0] - DOG_CX) * bw, REST[side][1]), False

    def draw_paws(self, c, fur, mitt, style="pads", pad=None, hoof=None, socks=None):
        now = c.now
        for side in "LR":
            (px, py), down = self.paw_pos(side, now)
            sx, sy0 = SHOULDER[side]
            sx = DOG_CX + (sx - DOG_CX) * c.bw
            self.line(sx, sy0, px, py, width=28, fill=INK, capstyle="round")
            self.line(sx, sy0, px, py, width=24, fill=fur, capstyle="round")
            h = 10 if down else 12
            if style == "hoof":
                if socks:
                    self.oval(px - 13, py - h - 10, px + 13, py + 2, fill=socks, outline=INK, width=2)
                self.rrect(px - 14, py - h + 2, px + 14, py + h, 6, fill=hoof, outline=INK, width=2)
                self.line(px - 9, py - h + 7, px + 9, py - h + 7, fill=mix(hoof, "#ffffff", 0.35), width=2)
                continue
            self.oval(px - 15, py - h, px + 15, py + h, fill=mitt, outline=INK, width=2)
            if side == "L" and now < self.thumb_until:  # giơ ngón cái
                self.rrect(px - 5, py - 24, px + 5, py - 6, 5, fill=mitt, outline=INK, width=2)
            elif not down:
                if style == "beans":
                    self.oval(px - 6, py - 1, px + 6, py + 7, fill=pad, outline="")
                    for bx in (-9, -3, 3, 9):
                        self.oval(px + bx - 2.5, py - 6, px + bx + 2.5, py - 1, fill=pad, outline="")
                else:
                    for bx in (-7, 0, 7):
                        self.oval(px + bx - 3, py + 1, px + bx + 3, py + 6, fill=pad, outline="")

    def draw_eyes(self, c, xs, y, rx=10, ry=11, pupil="round", lashes=False, colors=None):
        colors = colors or (c.lk["eye"],) * len(xs)
        for ex, color in zip(xs, colors):
            if c.petting or c.mood == "music":
                self.line(ex - rx, y + 3, ex, y - 5, ex + rx, y + 3, fill=INK, width=3, capstyle="round")
            elif c.asleep or c.blink:
                self.line(ex - rx, y - 1, ex, y + 4, ex + rx, y - 1, smooth=True, fill=INK, width=3,
                          capstyle="round")
            else:
                big = 1.2 if c.mood == "video" else 1.0
                ax, ay = rx * big, ry * big
                self.oval(ex - ax, y - ay, ex + ax, y + ay, fill=color, outline=INK, width=2)
                if pupil == "slit" and c.mood != "video":
                    self.oval(ex - ax * 0.22, y - ay * 0.8, ex + ax * 0.22, y + ay * 0.8, fill="#0d0a08", outline="")
                else:
                    self.oval(ex - ax * 0.5, y - ay * 0.65, ex + ax * 0.5, y + ay * 0.65, fill="#0d0a08", outline="")
                self.oval(ex + 1, y - ay + 3, ex + 6, y - ay + 9, fill="#ffffff", outline="")
                if c.mood == "video":
                    self.oval(ex - 6, y + 3, ex - 2, y + 7, fill="#ffffff", outline="")
                elif c.dayt == "late":                # đêm khuya: mí mắt díp xuống, mép mí võng cong
                    R = 1.1
                    pts = []
                    for i in range(9):                # nửa trên của mắt, từ phải sang trái
                        th = math.pi * i / 8
                        pts += [ex + ax * R * math.cos(th), y - ay * R * math.sin(th)]
                    edge = []                         # mép mí: võng xuống ở giữa
                    for i in range(9):
                        t = i / 8
                        edge += [ex - ax * R + 2 * ax * R * t, y + ay * 0.05 + ay * 0.5 * math.sin(math.pi * t)]
                    self.poly(*pts, *edge, fill=c.lk["fur"], outline="")
                    self.line(*edge, fill=INK, width=2.5, capstyle="round")
            if lashes and not (c.petting or c.mood == "music"):
                out = 1 if ex > 150 else -1
                for i in range(3):
                    bx = ex + out * (rx * 0.3 + i * rx * 0.3)
                    self.line(bx, y - ry * 0.85, bx + out * 4, y - ry * 0.85 - 5, fill=INK, width=1.5)

    def draw_blush(self, c, xs, y):
        if c.petting or c.mood == "music":
            for ex in xs:
                self.oval(ex - 8, y - 4, ex + 8, y + 4, fill=PINK, outline="")

    def draw_glasses(self, c, xs, y, r=15):
        glasses = c.acc["glasses"]
        if c.mood not in ("work", "workmusic") or glasses == "none":
            return
        for ex in xs:
            if glasses == "square":
                self.rrect(ex - r, y - r + 2, ex + r, y + r - 2, 6, fill="", outline=INK, width=2.5)
            else:
                self.oval(ex - r, y - r, ex + r, y + r, outline=INK, width=2.5)
            self.line(ex - r * 0.55, y - r * 0.55, ex - r * 0.2, y - r * 0.75, fill="#ffffff", width=2,
                      capstyle="round")
        self.line(xs[0] + r, y - 1, xs[1] - r, y - 1, fill=INK, width=2.5)

    def draw_headphones(self, c, band=(84, 90, 86, 30, 150, 4, 214, 30, 216, 90), cups=(68, 204),
                        cup_y=(60, 112), cup_w=28, mic=(80, 108, 92, 126, 120, 124), mic_end=(122, 124)):
        if c.mood not in ("music", "workmusic", "call"):
            return
        cup = c.acc["hp_color"]
        self.line(*band, smooth=True, width=11, fill=INK, capstyle="round")
        self.line(*band, smooth=True, width=7, fill=HP_BAND, capstyle="round")
        for x0 in cups:
            self.rrect(x0, cup_y[0], x0 + cup_w, cup_y[1], 10, fill=cup, outline=INK, width=2)
            self.rrect(x0 + 6, cup_y[0] + 10, x0 + cup_w - 6, cup_y[1] - 10, 6, fill=mix(cup, "#ffffff", 0.45),
                       outline="")
        if c.mood == "call":
            self.line(*mic, smooth=True, width=4, fill=INK, capstyle="round")
            mx, my = mic_end
            self.oval(mx - 6, my - 6, mx + 6, my + 6, fill=HP_BAND, outline=INK, width=1)

    def draw_hat(self, c, cx, top, band_y, hw, bow):
        acc = c.acc
        hc = acc["hat_color"]
        special = {"newyear": "party", "birthday": "party", "christmas": "santa", "halloween": "pumpkin"}.get(c.occ)
        if special:
            self.draw_occasion_hat(special, cx, top, band_y, hw)
        elif acc["hat"] == "beanie":
            self.poly(cx - hw, band_y + 10, cx - hw * 0.93, top + 12, cx, top, cx + hw * 0.93, top + 12,
                      cx + hw, band_y + 10, smooth=True, fill=hc, outline=INK, width=2)
            self.rrect(cx - hw - 4, band_y, cx + hw + 4, band_y + 18, 8, fill=mix(hc, "#ffffff", 0.35),
                       outline=INK, width=2)
            self.oval(cx - 9, top - 4, cx + 9, top + 14, fill=mix(hc, "#ffffff", 0.6), outline=INK, width=2)
        elif acc["hat"] == "bow":
            bx, by = bow
            self.poly(bx, by, bx - 18, by - 12, bx - 18, by + 12, fill=hc, outline=INK, width=2)
            self.poly(bx, by, bx + 18, by - 12, bx + 18, by + 12, fill=hc, outline=INK, width=2)
            self.oval(bx - 6, by - 6, bx + 6, by + 6, fill=mix(hc, "#ffffff", 0.3), outline=INK, width=2)

    def draw_sweat(self, c, x, y):
        if c.fx["sweat"] and (len(self.key_times) >= c.beh["sweat_kps"] * 3 or c.scratching):
            t = (c.now * 1.3) % 1
            y += t * 22
            self.poly(x - 5, y + 2, x, y - 9, x + 5, y + 2, fill="#8fd3ff", outline="")
            self.oval(x - 5, y - 2, x + 5, y + 8, fill="#8fd3ff", outline=INK, width=1)

    def draw_collar(self, c, pts, charm_xy):
        acc = c.acc
        if c.occ == "tet":
            self.draw_scarf(pts)
            return
        if not acc["collar"]:
            return
        tag = self.tag
        self.line(*pts, smooth=True, width=12, fill=INK, capstyle="round")
        self.line(*pts, smooth=True, width=8, fill=acc["collar_color"], capstyle="round")
        self.tag = None  # mặt dây không co giãn theo thân để khỏi bị méo
        x, y = charm_xy
        if acc["charm"] == "bell":
            self.oval(x - 7, y - 7, x + 7, y + 7, fill="#ffd43b", outline=INK, width=1.5)
            self.line(x - 4, y + 2, x + 4, y + 2, fill=INK, width=1.5)
            self.oval(x - 1.5, y + 2, x + 1.5, y + 5, fill=INK, outline="")
        elif acc["charm"] == "tag":
            self.oval(x - 9, y - 8, x + 9, y + 10, fill="#ffd43b", outline=INK, width=1.5)
            self.text(x, y + 1, (self.st["name"] or "?")[:1].upper(), 10, fill=INK)
        self.tag = tag

    # ---------- vẽ cả cảnh ----------
    def draw(self, now):
        """Ghi cả cảnh vào Scene rồi chỉ cập nhật những hình thay đổi lên canvas (xem scene.py)."""
        canvas = self.c
        self.c = scene = scene_for(canvas)
        try:
            self._draw_scene(now)
        finally:
            self.c = canvas
        return scene.commit()

    def _draw_scene(self, now):
        c = self.c
        c.delete("all")
        self.tag = None
        sp = self.sp
        mood = self.mood
        musical = mood in ("music", "workmusic")
        petting = now < self.pet_until
        typing = any(p["held"] for p in self.paws.values())
        ctx = types.SimpleNamespace(
            now=now, lk=self.look, acc=self.st["acc"], fx=self.st["fx"], beh=self.st["beh"], mood=mood,
            asleep=mood == "sleep", petting=petting, typing=typing, musical=musical,
            beat=max(0.0, 1 - (now - self.cur_beat) / 0.3) if musical else 0.0,
            happy=petting or typing or musical, blink=self.next_blink <= now <= self.next_blink + 0.15,
            bw=self.st["shape"]["body"] / 100, hs=self.st["shape"]["head"] / 100,
            scratching=now < self.scratch_until, dark=mix(self.look["fur"], "#000000", 0.35),
            occ=self.occ, dayt=self.dayt)

        if ctx.occ == "newyear":
            self.draw_fireworks(now)

        # 1) Phía sau: đuôi, thân (tag "body" để co giãn ngang theo độ mập), vòng cổ
        sp.draw_back(self, ctx)
        self.tag = None
        if ctx.bw != 1:
            c.scale("body", DOG_CX * self.S, 0, ctx.bw, 1)
        # 2) Đầu (tag "head" để phóng to/thu nhỏ và nhún theo nhạc)
        self.tag = "head"
        sp.draw_head(self, ctx)
        self.tag = None

        # 3) Bàn phím (phím cách ở hàng trên cùng, sát người)
        fx, beh = ctx.fx, ctx.beh
        self.rrect(KB_X0, KB_Y0, KB_X1, KB_Y1, 10, fill="#e9e4dc", outline=INK, width=2)
        sy = KB_Y0 + 9
        kc = (KB_X0 + KB_X1) / 2
        self.rect(kc - 45, sy - 4, kc + 45, sy + 4, fill="#fbf9f5", outline="#b9b2a6")
        for row in range(1, 5):
            n = 13
            for i in range(n):
                x = KB_X0 + 14 + (i + 0.5) / n * (KB_X1 - KB_X0 - 28)
                y = KB_Y0 + 9 + row * 11
                self.rect(x - 6, y - 4, x + 6, y + 4, fill="#fbf9f5", outline="#b9b2a6")
        for x, y, *_ in self.pressed.values():
            self.rect(x - 7, y - 5, x + 7, y + 5, fill="#ffd166", outline=INK)

        # 4) Chuột (nút bấm & con lăn quay ra xa linh vật, về phía bạn)
        mx, my = self.mouse_center()
        self.rrect(*MOUSE_PAD, 8, fill="#c9d6e3", outline=INK, width=2)
        self.oval(mx - 16, my - 22, mx + 16, my + 22, fill="#fafafa", outline=INK, width=2)
        self.line(mx, my + 6, mx, my + 22, fill=INK, width=1)
        self.rrect(mx - 2.5, my + 9, mx + 2.5, my + 17, 2, fill="#9aa6b2", outline="")
        if now < self.water_until:
            prop = "water"
        else:
            prop = ({"birthday": "cake", "tet": "envelope", "midautumn": "lantern"}.get(ctx.occ)
                    or {"morning": "coffee", "lunch": "lunchbox"}.get(ctx.dayt))
        if prop:
            self.draw_desk_prop(prop, now)
        if mood == "video":
            self.tag = "popcorn"
            self.draw_popcorn(now)
            self.tag = None
            dx = getattr(sp, "POPCORN_DX", 0)
            if dx:
                c.move("popcorn", dx * self.S, 0)

        # 5) Phía trước: tay / chân / đầu rắn...
        sp.draw_front(self, ctx)
        self.tag = None

        # 6) Biến đổi đầu: cỡ đầu, nhún theo nhạc, gật gù khi khen
        neck = sp.neck(self, ctx) if hasattr(sp, "neck") else sp.NECK
        if ctx.hs != 1:
            c.scale("head", neck[0] * self.S, neck[1] * self.S, ctx.hs, ctx.hs)
        hdx = hdy = 0.0
        if musical:
            amp = 1.0 if mood == "music" else 0.55
            hdx, hdy = math.sin(now * 2.4) * 4 * amp, ctx.beat * 5 * amp
        if now < self.nod_until:
            hdy += abs(math.sin((self.nod_until - now) * 7)) * 6
        if hdx or hdy:
            c.move("head", hdx * self.S, hdy * self.S)

        # 7) Hiệu ứng nổi
        for x, y, born in self.bursts:
            a = (now - born) / 0.4
            r = 8 + a * 14
            for ang in range(0, 360, 45):
                rad = math.radians(ang)
                self.line(x + math.cos(rad) * r * 0.6, y + math.sin(rad) * r * 0.6,
                          x + math.cos(rad) * r, y + math.sin(rad) * r, fill="#f59f00", width=2)
            self.text(x, y - 26 - a * 8, sp.BURST_TEXT, 13, fill="#e8590c")
        for t, x, y, born in self.labels:
            a = now - born
            self.text(x, y - a * 35, t, 15, fill=INK)
        for x, born in self.hearts:
            a = now - born
            self.text(x + math.sin(a * 6) * 5, 30 - a * 30, "♥", 18, fill="#ff6b8b")
        for x, born, ch, color in self.notes:
            a = now - born
            drift = 1 if x > 150 else -1
            self.text(x + drift * a * 18 + math.sin(a * 5) * 5, 70 - a * 38, ch, 18 + a * 4, fill=color)
        if fx["combo"] and self.combo >= beh["combo_min"]:
            pulse = 1 + 0.15 * math.sin(now * 12)
            self.text(290, 160, f"★ combo x{self.combo}", 13 * pulse, fill="#f76707")
        if ctx.asleep:
            z = (now * 0.6) % 1
            self.text(205 + z * 15, 30 - z * 25, "z", 14 + z * 6, fill=INK)
        if ctx.occ == "birthday":
            self.draw_confetti(now)
        if self.bubble:
            self.draw_bubble(self.bubble[0])
        if self.paused.get():
            self.text(150, 14, "⏸ tạm dừng", 13, fill=INK)
        elif self.hook_error:
            self.text(150, 14, "không nghe được phím", 12, fill="#c0392b")
        if OX:
            c.move("all", OX * self.S, 0)

    # ---------- ngày lễ & giờ trong ngày ----------
    def draw_occasion_hat(self, kind, cx, top, band_y, hw):
        if kind == "party":                       # mũ tiệc hình nón, đội nghiêng
            bx, half = cx + hw * 0.3, hw * 0.34
            by = max(band_y + 6, 42)                # đầu sát mép trên (ngựa): hạ chân mũ để mũ không bị cắt
            ax, ay = cx + hw * 0.58, by - 34
            self.poly(bx - half, by, ax, ay, bx + half, by, fill="#ffd43b", outline=INK, width=2)
            for t, col in ((0.38, "#ff6b8b"), (0.68, "#4dabf7")):
                lx0, ly0 = bx - half + (ax - bx + half) * t, by + (ay - by) * t
                lx1, ly1 = bx + half + (ax - bx - half) * t, by + (ay - by) * t
                self.line(lx0, ly0, lx1, ly1, fill=col, width=4)
            self.oval(ax - 6, ay - 6, ax + 6, ay + 6, fill="#ff6b8b", outline=INK, width=1.5)
        elif kind == "santa":                     # mũ Noel, chóp rủ sang phải
            self.poly(cx - hw * 0.92, band_y + 4, cx - hw * 0.55, top + 8, cx + hw * 0.1, top,
                      cx + hw * 0.75, top + 10, cx + hw * 1.02, top + 26, cx + hw * 0.6, band_y + 4,
                      smooth=True, fill="#e03131", outline=INK, width=2)
            self.rrect(cx - hw - 3, band_y, cx + hw + 3, band_y + 15, 7, fill="#ffffff", outline=INK, width=2)
            self.oval(cx + hw * 1.02 - 8, top + 20, cx + hw * 1.02 + 8, top + 36, fill="#ffffff", outline=INK, width=2)
        elif kind == "pumpkin":                   # bí ngô Halloween đội trên đầu
            y0, y1 = max(6, top - 2), band_y + 12
            self.rect(cx - 4, y0 - 10, cx + 4, y0 + 4, fill="#2b8a3e", outline=INK, width=1.5)
            self.oval(cx - hw * 0.82, y0, cx + hw * 0.82, y1, fill="#f08c00", outline=INK, width=2)
            for dx in (-0.4, 0.4):
                self.line(cx + hw * dx * 0.6, y0 + 3, cx + hw * dx, (y0 + y1) / 2, cx + hw * dx * 0.6, y1 - 3,
                          smooth=True, fill="#c45f00", width=2)
            my = (y0 + y1) / 2
            for ex in (cx - hw * 0.28, cx + hw * 0.28):
                self.poly(ex - 6, my + 2, ex, my - 7, ex + 6, my + 2, fill="#3b2416", outline="")
            self.line(cx - 12, my + 8, cx - 6, my + 12, cx, my + 8, cx + 6, my + 12, cx + 12, my + 8,
                      fill="#3b2416", width=2.5)

    def draw_scarf(self, pts):
        """Khăn đỏ ngày Tết (thay cho vòng cổ), có hai đuôi khăn."""
        self.line(*pts, smooth=True, width=18, fill=INK, capstyle="round")
        self.line(*pts, smooth=True, width=14, fill="#e03131", capstyle="round")
        self.line(*pts, smooth=True, width=2, fill="#ffd43b")
        tag = self.tag
        self.tag = None
        x, y = pts[-2] - 10, pts[-1] + 2
        self.poly(x, y, x + 14, y + 4, x + 18, y + 34, x + 6, y + 32, fill="#e03131", outline=INK, width=2)
        self.poly(x - 4, y + 2, x + 6, y + 6, x + 2, y + 30, x - 9, y + 26, fill="#c92a2a", outline=INK, width=2)
        self.tag = tag

    def draw_desk_prop(self, kind, now):
        """Đồ vật đặt trên bàn, bên phải bàn phím."""
        x, base = 318, 239
        if kind == "water":                       # cốc nước
            self.poly(x - 12, base - 32, x + 12, base - 32, x + 9, base, x - 9, base,
                      fill="#e7f5ff", outline=INK, width=2)
            self.poly(x - 10.5, base - 20, x + 10.5, base - 20, x + 8.5, base - 2, x - 8.5, base - 2,
                      fill="#74c0fc", outline="")
            self.line(x - 6, base - 28, x - 4, base - 6, fill="#ffffff", width=2)
        elif kind == "coffee":                    # cốc cà phê bốc khói
            for i, sx in enumerate((x - 5, x + 3)):
                pts = []
                for k in range(5):
                    yy = base - 30 - k * 5
                    pts += [sx + math.sin(now * 3 + k * 1.3 + i) * 2.5, yy]
                self.line(*pts, smooth=True, fill="#adb5bd", width=2, capstyle="round")
            self.oval(x + 6, base - 22, x + 18, base - 8, fill="", outline=INK, width=3)
            self.rrect(x - 12, base - 28, x + 10, base, 5, fill="#ffffff", outline=INK, width=2)
            self.oval(x - 10, base - 28, x + 8, base - 23, fill="#7a4b2a", outline=INK, width=1)
        elif kind == "lunchbox":                  # hộp cơm và đũa
            self.line(x - 16, base - 34, x + 6, base - 14, fill="#c98a3c", width=3, capstyle="round")
            self.line(x - 10, base - 36, x + 10, base - 15, fill="#c98a3c", width=3, capstyle="round")
            self.rrect(x - 18, base - 18, x + 18, base, 5, fill="#ff922b", outline=INK, width=2)
            self.line(x - 18, base - 11, x + 18, base - 11, fill=INK, width=1.5)
            self.oval(x - 5, base - 9, x + 5, base - 2, fill="#ffffff", outline="")
        elif kind == "envelope":                  # bao lì xì
            self.rrect(x - 14, base - 34, x + 14, base, 3, fill="#e03131", outline=INK, width=2)
            self.oval(x - 8, base - 24, x + 8, base - 8, fill="#ffd43b", outline="#b08900", width=1)
            self.text(x, base - 16, "Lộc", 7, fill="#c92a2a")
        elif kind == "lantern":                   # đèn ông sao
            glow = 0.5 + 0.5 * math.sin(now * 6)
            self.oval(x - 20, base - 62, x + 20, base - 22, fill=mix("#fff3bf", "#ffffff", glow * 0.5), outline="")
            self.line(x, base - 26, x, base, fill="#8b5a2b", width=3)
            pts = []
            for i in range(10):
                r = 17 if i % 2 == 0 else 7
                th = -math.pi / 2 + i * math.pi / 5
                pts += [x + r * math.cos(th), base - 42 + r * math.sin(th)]
            self.poly(*pts, fill="#ff6b6b", outline="#e8590c", width=2)
            self.line(x, base - 28, x - 3, base - 18, fill="#fcc419", width=2)
        elif kind == "cake":                      # bánh kem có nến
            fl = math.sin(now * 12) * 1.5
            self.oval(x - 3 + fl * 0.3, base - 44, x + 3 + fl * 0.3, base - 34 + fl, fill="#ffa94d", outline="")
            self.rect(x - 2, base - 35, x + 2, base - 22, fill="#74c0fc", outline=INK, width=1)
            self.rrect(x - 18, base - 22, x + 18, base, 5, fill="#f783ac", outline=INK, width=2)
            self.line(x - 18, base - 18, x - 9, base - 13, x, base - 18, x + 9, base - 13, x + 18, base - 18,
                      smooth=True, fill="#ffffff", width=4)

    def draw_fireworks(self, now):
        """Pháo hoa năm mới sau lưng linh vật. Mỗi lúc chỉ một chùm (thay phiên trái/phải) để vùng
        phải vẽ lại nhỏ: Tk gộp mọi chỗ thay đổi thành một hình chữ nhật."""
        n = int(now / 0.9)
        t = (now % 0.9) / 0.9
        if t > 0.9:
            return
        cx, cy = ((52, 52), (252, 40))[n % 2]
        col = ("#ff6b8b", "#ffd43b", "#4dabf7", "#69db7c")[n % 4]
        if t > 0.65:
            col = mix(col, "#ffffff", 0.5)          # chỉ đổi màu một lần mỗi chùm
        r = 8 + 28 * t
        for k in range(8):                          # 8 tia nét tròn đầu (ít hình = nhẹ CPU)
            th = k * math.pi / 4 + n * 0.4
            dx, dy = math.cos(th), math.sin(th)
            self.line(cx + dx * r * 0.5, cy + dy * r * 0.5, cx + dx * r, cy + dy * r, fill=col, width=3.5,
                      capstyle="round")

    def draw_confetti(self, now):
        """Hoa giấy bay lên rồi rơi quanh chiếc bánh (giữ trong một vùng nhỏ bên phải)."""
        cols = ("#ff6b8b", "#ffd43b", "#4dabf7", "#69db7c", "#b197fc")
        for i in range(7):
            ph = (now * 0.45 + i / 7) % 1
            x = 300 + (i * 13) % 36 + math.sin(now * 2 + i) * 3
            y = 196 - math.sin(ph * math.pi) * 46
            self.rect(x - 2, y - 3, x + 2, y + 3, fill=cols[i % 5], outline="")

    def draw_popcorn(self, now):
        self.poly(130, 146, 170, 146, 164, 186, 136, 186, fill="#ffffff", outline=INK, width=2)
        for x in (138, 150, 162):
            self.poly(x - 4, 146, x + 4, 146, x + 3, 186, x - 3, 186, fill="#e03131", outline="")
        self.poly(130, 146, 170, 146, 164, 186, 136, 186, fill="", outline=INK, width=2)
        for i, (x, y) in enumerate(((136, 142), (146, 138), (156, 141), (165, 143), (151, 132), (141, 134))):
            wob = math.sin(now * 3 + i) * 0.8
            self.oval(x - 6, y - 5 + wob, x + 6, y + 5 + wob, fill="#fff3c4", outline=INK, width=1)

    def draw_bubble(self, text):
        w = len(text) * 7.6 + 18
        x0, y0 = 336 - w, 10
        self.rrect(x0, y0, 336, y0 + 26, 10, fill="#ffffff", outline=INK, width=2)
        self.poly(x0 + 10, y0 + 24, x0 + 2, y0 + 36, x0 + 20, y0 + 24, fill="#ffffff", outline="")
        self.line(x0 + 9, y0 + 25, x0 + 2, y0 + 36, x0 + 20, y0 + 26, fill=INK, width=2)
        self.text(x0 + w / 2, y0 + 13, text, 12, fill=INK)


def main():
    if not platforms.single_instance():
        platforms.notify_running()  # đã có một bản đang chạy: nhờ nó hiện linh vật lên, không mở thêm
        return
    pet = Pet()
    pet.root.mainloop()


if __name__ == "__main__":
    main()
