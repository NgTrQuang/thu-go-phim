"""Kiểm thử ngày lễ & giờ trong ngày: lịch âm, chọn dịp theo ngày, giờ trong ngày, lời chào mỗi ngày
một lần, nhắc khuya không quá dày, sinh nhật sai dạng bị bỏ, và vẽ tăng dần vẫn giống vẽ lại từ đầu."""
import datetime as dt, json, os, sys, tempfile, time, tkinter as tk
APP_DIR = sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, APP_DIR)
import cho_go_phim as app
import occasions as oc
app.SETTINGS_PATH = os.path.join(tempfile.mkdtemp(), "settings.json")


class FakeAudio:
    enabled = True; kind = None; app = ""; level = 0.0; beat = 0.0; extra = {}
    def start(self): pass
    def stop(self): pass


app.platforms.AudioWatcher = lambda **kw: FakeAudio()
app.platforms.Tray = None
ok = []
def check(c, l): ok.append(bool(c)); print(("PASS " if c else "FAIL ") + l)
D = dt.date

# ---------- lịch âm: so với ngày đã biết (có 1985, 2007: lịch Việt Nam khác lịch Trung Quốc) ----------
known_tet = {1985: (1, 21), 2007: (2, 17), 2020: (1, 25), 2021: (2, 12), 2022: (2, 1), 2023: (1, 22),
             2024: (2, 10), 2025: (1, 29), 2026: (2, 17)}
known_mid = {2022: (9, 10), 2023: (9, 29), 2024: (9, 17), 2025: (10, 6)}
bad = [y for y, (m, d) in known_tet.items() if oc.tet(y) != D(y, m, d)]
check(not bad, f"Tết Nguyên Đán đúng {len(known_tet)} năm đã biết (kể cả 1985, 2007)")
bad = [y for y, (m, d) in known_mid.items() if oc.mid_autumn(y) != D(y, m, d)]
check(not bad, f"Trung thu đúng {len(known_mid)} năm đã biết")

# ---------- chọn dịp theo ngày ----------
cases = [
    (D(2026, 12, 31), "", "newyear"), (D(2027, 1, 1), "", "newyear"), (D(2027, 1, 2), "", None),
    (D(2027, 2, 5), "", "tet"), (D(2027, 2, 8), "", "tet"), (D(2027, 2, 9), "", None), (D(2027, 2, 4), "", None),
    (D(2027, 9, 14), "", "midautumn"), (D(2027, 9, 15), "", "midautumn"), (D(2027, 9, 16), "", None),
    (D(2027, 10, 31), "", "halloween"), (D(2027, 12, 20), "", "christmas"), (D(2027, 12, 26), "", "christmas"),
    (D(2027, 12, 27), "", None), (D(2027, 3, 24), "24/03", "birthday"), (D(2027, 2, 6), "6/2", "birthday"),
    (D(2027, 3, 24), "99/99", None), (D(2026, 12, 29), "", None),
]
wrong = [(d, b, e, oc.occasion(d, b)) for d, b, e in cases if oc.occasion(d, b) != e]
check(not wrong, f"chọn đúng dịp cho {len(cases)} ngày mẫu (sinh nhật được ưu tiên hơn Tết)" + (f" — sai: {wrong}" if wrong else ""))
T = lambda h, m: dt.datetime(2027, 1, 5, h, m)
dcases = [(T(4, 59), "late"), (T(5, 0), "morning"), (T(8, 59), "morning"), (T(9, 0), None), (T(11, 29), None),
          (T(11, 30), "lunch"), (T(12, 59), "lunch"), (T(13, 0), None), (T(22, 59), None), (T(23, 0), "late")]
wrong = [(t.time(), e, oc.daytime(t)) for t, e in dcases if oc.daytime(t) != e]
check(not wrong, f"giờ trong ngày đúng ở {len(dcases)} mốc giờ" + (f" — sai: {wrong}" if wrong else ""))

# ---------- cài đặt ----------
with open(app.SETTINGS_PATH, "w", encoding="utf-8") as f:
    json.dump({"fun": {"birthday": "31/02", "occasions": "có"}}, f)
st = app.load_settings()
check(st["fun"]["birthday"] == "" and st["fun"]["occasions"] is True, "sinh nhật sai (31/02) và kiểu sai bị bỏ khi nạp")
os.remove(app.SETTINGS_PATH)

# ---------- trong app: lời chào, nhắc khuya ----------
pet = app.Pet(); pet.stop_hook(); pet.process_pointer = lambda now: None
pet.tick = lambda: None
OPTS = ("fill", "outline", "width", "text", "font", "smooth", "capstyle")


def dump(cv):
    out = []
    for i in cv.find_all():
        o = tuple((k, cv.itemcget(i, k)) for k in OPTS if k in cv.itemconfigure(i))
        out.append((cv.type(i), tuple(round(v, 1) for v in cv.coords(i)), o))
    return out


def run():
    now = time.monotonic()
    pet.next_fun = now + 1e9; pet.occ, pet.dayt = "newyear", None
    pet.st["fun"]["greeted"] = ""; pet.last_input = now; pet.bubble = None
    pet.update_fun(now)
    check(pet.bubble and "New Year" in pet.bubble[0], f"lần đầu dùng máy trong ngày: chào “{pet.bubble and pet.bubble[0]}”")
    pet.bubble = None; pet.update_fun(now + 1)
    check(pet.bubble is None, "  chỉ chào một lần mỗi ngày")
    pet.occ, pet.dayt = None, "late"; pet.next_late_nag = 0; pet.last_work = pet.last_input = now + 10
    pet.update_fun(now + 10)
    check(pet.bubble and "ngủ" in pet.bubble[0], "đêm khuya, đang làm việc: nhắc đi ngủ")
    pet.bubble = None; pet.last_work = now + 600; pet.last_input = now + 600; pet.next_yawn = now + 1e9
    pet.update_fun(now + 600)
    check(pet.bubble is None, "  nhắc lại sau 10 phút: KHÔNG (tối đa 1 lần / 30 phút)")
    pet.force_occasion = "birthday"; pet.st["fun"]["greeted"] = ""; pet.update_fun(now + 700)
    check(pet.occ == "birthday" and pet.st["fun"]["greeted"] == "", "xem thử dịp: hiện đúng dịp, không tính là đã chào")
    # vẽ tăng dần phải giống vẽ lại từ đầu, với mọi dịp và mọi linh vật
    ref = tk.Canvas(pet.root, width=10, height=10)
    diffs = []
    for sp in app.SPECIES:
        pet.switch_species(sp)
        for o in list(oc.NAMES) + list(oc.DAYTIME_NAMES):
            pet.force_occasion = o; pet.force_mood = "idle"; pet.next_fun = 0
            for k in range(6):
                t = now + 800 + k * 0.07
                pet.update_fun(t); pet.draw(t)
            ref.delete("all"); ref._scene = None
            pet.draw_to(ref, pet.S, t)
            if dump(pet.c) != dump(ref):
                diffs.append((sp, o))
    check(not diffs, "vẽ tăng dần = vẽ lại từ đầu cho 4 linh vật x 9 dịp" + (f" — khác: {diffs}" if diffs else ""))
    pet.quit()
    print(f"{sum(ok)}/{len(ok)} đạt")


pet.root.after(300, run)
pet.root.mainloop()
