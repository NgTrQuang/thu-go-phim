"""Kiểm thử Scene (vẽ tăng dần): sau nhiều khung hình, canvas phải GIỐNG HỆT vẽ lại từ đầu.

Tại mỗi điểm kiểm tra: vẽ khung đó lên canvas chính (cập nhật tăng dần) và lên một canvas mới
tinh (vẽ từ đầu), rồi so từng hình theo đúng thứ tự lớp: loại, toạ độ, màu, nét, chữ...
"""
import os, sys, tempfile, time, tkinter as tk
APP_DIR = sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, APP_DIR)
import cho_go_phim as app
app.SETTINGS_PATH = os.path.join(tempfile.mkdtemp(), "settings.json")


class FakeAudio:
    enabled = True; kind = None; app = ""; level = 0.0; beat = 0.0; extra = {}
    def start(self): pass
    def stop(self): pass


app.platforms.AudioWatcher = lambda **kw: FakeAudio()
app.platforms.Tray = None   # không tạo biểu tượng khay trong lúc kiểm thử
OPTS = ("fill", "outline", "width", "text", "font", "smooth", "capstyle", "joinstyle", "anchor", "dash")
ok = []
def check(c, l): ok.append(bool(c)); print(("PASS " if c else "FAIL ") + l)


def dump(cv):
    out = []
    for i in cv.find_all():
        o = {}
        for k in OPTS:
            try:
                o[k] = cv.itemcget(i, k)
            except tk.TclError:
                pass
        out.append((cv.type(i), tuple(round(v, 1) for v in cv.coords(i)), tuple(sorted(o.items()))))
    return out


pet = app.Pet(); pet.stop_hook(); pet.process_pointer = lambda now: None
pet.tick = lambda: None   # tự điều khiển từng khung
ref = tk.Canvas(pet.root, width=10, height=10)
stats = {"frames": 0, "changed": 0, "items": 0}


def frame(now):
    pet.update_mood(now)
    changed = pet.draw(now)
    stats["frames"] += 1; stats["changed"] += changed; stats["items"] += len(pet.c.find_all())


def compare(label, now):
    ref.delete("all"); ref._scene = None
    pet.draw_to(ref, pet.S, now)
    a, b = dump(pet.c), dump(ref)
    same = a == b
    if not same:
        diff = next((i for i, (x, y) in enumerate(zip(a, b)) if x != y), min(len(a), len(b)))
        print(f"   khác ở hình #{diff}: {a[diff] if diff < len(a) else '-'} != {b[diff] if diff < len(b) else '-'}"
              f" (số hình {len(a)} / {len(b)})")
    check(same, label)


def run():
    t0 = time.monotonic()
    scenarios = []
    for sp in app.SPECIES:
        for mood in ("idle", "work", "music", "workmusic", "call", "video", "sleep"):
            scenarios.append((sp, mood))
    for sp, mood in scenarios:
        if pet.st["species"] != sp:
            pet.switch_species(sp)
        pet.force_mood = mood
        pet.last_input = t0 - (1000 if mood == "sleep" else 0)
        for f in range(25):                       # 25 khung liên tiếp, có gõ phím xen kẽ
            now = t0 + stats["frames"] * 0.05
            if mood in ("work", "workmusic") and f % 6 == 0:
                pet.on_key_down(now, 0x41 + f % 20, 0, 0)
            if f % 6 == 3:
                for vk in list(pet.held):
                    pet.on_key_up(now, vk) if hasattr(pet, "on_key_up") else None
            if f == 10 and mood == "work":
                pet.say("thử bong bóng", 0.3)
            frame(now)
        compare(f"{app.SPECIES[sp].NAME:4s} / {mood}", now)
    # đổi kích thước, vóc dáng, ẩn bớt hiệu ứng giữa chừng
    pet.st["fx"]["scale"] = 60; pet.apply_runtime(); frame(now + 1); compare("sau khi đổi kích thước", now + 1)
    pet.st["shape"]["body"] = 70; frame(now + 1.05); compare("sau khi đổi vóc dáng", now + 1.05)
    n = stats["frames"]
    print(f"Trung bình: {stats['items'] / n:.0f} hình/khung, chỉ {stats['changed'] / n:.1f} hình được cập nhật/khung")
    pet.quit()
    print(f"{sum(ok)}/{len(ok)} đạt")


pet.root.after(300, run)
pet.root.mainloop()
