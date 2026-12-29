"""Kiểm thử nhắc nghỉ ngơi và thống kê "Hôm nay"."""
import datetime as dt, json, os, sys, tempfile, time
APP_DIR = sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, APP_DIR)
import cho_go_phim as app
import wellbeing as wb
TMP = tempfile.mkdtemp(prefix="thu_go_phim_care_")
app.SETTINGS_PATH = os.path.join(TMP, "settings.json")


class FakeAudio:
    enabled = True; kind = None; app = ""; level = 0.0; beat = 0.0; extra = {}
    def start(self): pass
    def stop(self): pass


app.platforms.AudioWatcher = lambda **kw: FakeAudio()
app.platforms.Tray = None
ok = []
def check(c, l): ok.append(bool(c)); print(("PASS " if c else "FAIL ") + l)
CARE = dict(break_on=True, break_min=50, water_on=True, water_min=60)

# ---------- BreakTimer: mô phỏng từng giây ----------
def run(timer, start, secs, active=True, quiet=False, care=CARE):
    evs = []
    for s in range(int(secs)):
        t = start + s
        for e in timer.update(t, active, quiet, care):
            evs.append((round((t - T0) / 60, 1), e))
    return evs

T0 = 1000.0
t = wb.BreakTimer(T0)
evs = run(t, T0, 50 * 60 + 5)
check([e for _, e in evs] == ["break"] and evs[0][0] == 50.0, f"làm liên tục 50 phút: nhắc nghỉ đúng phút 50 ({evs})")
evs = run(t, T0 + 50 * 60 + 5, 30 * 60)
check([m for m, e in evs if e == "break"] == [60.0], f"  vẫn làm tiếp: nhắc lại đúng 1 lần ở phút 60 rồi thôi ({evs})")
check([m for m, e in evs if e == "water"] == [60.0], f"  nhắc uống nước sau 60 phút, không cùng lúc với nhắc nghỉ")
check(len({m for m, e in evs}) == 1 and evs[0][1] == "break", "  trùng giờ: nhắc nghỉ trước, nhắc nước giây sau")
now = T0 + 80 * 60
run(t, now, 6 * 60, active=False)                       # nghỉ 6 phút
evs = run(t, now + 6 * 60, 2)
check(("rested" in [e for _, e in evs]) and t.worked(now + 6 * 60 + 2) < 5, "nghỉ 6 phút: tính 1 lần nghỉ, đếm lại từ 0")
t2 = wb.BreakTimer(T0)
run(t2, T0, 20 * 60)
run(t2, T0 + 20 * 60, 4 * 60, active=False)             # nghỉ 4 phút: chưa đủ 5 phút
evs = run(t2, T0 + 24 * 60, 27 * 60)
check([m for m, e in evs if e == "break"] == [50.0], "nghỉ 4 phút thì không tính: vẫn nhắc ở phút 50")
t3 = wb.BreakTimer(T0)
evs = run(t3, T0, 55 * 60, quiet=True)
check(not evs, "đang họp: không nhắc")
evs = run(t3, T0 + 55 * 60, 2)
check([e for _, e in evs] == ["break"], "  họp xong: nhắc ngay")
t4 = wb.BreakTimer(T0); t4.snooze(T0 + 1, 3600)
evs = run(t4, T0, 59 * 60)
check(not evs, "tạm tắt nhắc 1 giờ: không nhắc trong giờ đó")
t5 = wb.BreakTimer(T0)
run(t5, T0, 50 * 60 + 1); t5.dismiss("break")
evs = run(t5, T0 + 50 * 60 + 1, 30 * 60, care=dict(CARE, water_on=False))
check(not evs, "bấm vào linh vật khi đang nhắc: không nhắc lại lần hai")
evs = run(wb.BreakTimer(T0), T0, 70 * 60, care=dict(CARE, break_on=False, water_on=False))
check(not evs, "tắt cả hai: không nhắc gì")

# ---------- Stats ----------
p = os.path.join(TMP, "s1.json")
s = wb.Stats(p)
for _ in range(5):
    s.add("keys")
s.add("work_s", 90.5); s.top("best_combo", 30); s.top("best_combo", 12)
old = (dt.date.today() - dt.timedelta(days=40)).isoformat()
s.days[old] = dict.fromkeys(wb.FIELDS, 1)
s.save()
s2 = wb.Stats(p)
td = s2.today()
check(td["keys"] == 5 and td["work_s"] == 90.5 and td["best_combo"] == 30, "lưu rồi đọc lại đúng số phím, thời gian, combo cao nhất")
check(old not in s2.days, "chỉ giữ 30 ngày gần nhất")
raw = open(p, encoding="utf-8").read()
check(set(json.loads(raw)["days"][dt.date.today().isoformat()]) == set(wb.FIELDS),
      "stats.json chỉ có các con số (" + ", ".join(wb.FIELDS) + ")")
with open(p, "w", encoding="utf-8") as f:
    json.dump({"days": {"rác": {"keys": 1}, "2026-01-01": {"keys": -5, "work_s": "x", "pets": 3}, "2026-01-02": 7}}, f)
s3 = wb.Stats(p)
check(list(s3.days) == ["2026-01-01"] and s3.days["2026-01-01"]["keys"] == 0 and s3.days["2026-01-01"]["pets"] == 3,
      "file hỏng / sai kiểu: bỏ phần sai, giữ phần đúng")
last = s2.last(7)
check(len(last) == 7 and last[-1][0] == dt.date.today() and last[0][1]["keys"] == 0, "7 ngày gần nhất, ngày trống = 0")
s2.save = lambda: setattr(s2, "saved", getattr(s2, "saved", 0) + 1)
s2.next_save = 0
for k in range(600):
    s2.add("keys"); s2.maybe_save(k)
check(s2.saved == 2, f"ghi đĩa thưa: 600 giây có số liệu mới chỉ ghi {s2.saved} lần (mỗi 5 phút)")

# ---------- cài đặt ----------
with open(app.SETTINGS_PATH, "w", encoding="utf-8") as f:
    json.dump({"care": {"break_min": 2, "water_min": 9999, "water_on": "có"}}, f)
st = app.load_settings()
check(st["care"] == dict(break_on=True, break_min=15, water_on=False, water_min=240), f"số phút ngoài khoảng bị kẹp lại, kiểu sai bị bỏ ({st['care']})")
os.remove(app.SETTINGS_PATH)

# ---------- trong app ----------
check(app.stats_path().startswith(TMP), "kiểm thử không đụng stats.json thật của bạn")
pet = app.Pet(); pet.stop_hook(); pet.process_pointer = lambda now: None
pet.tick = lambda: None


def run_app():
    now = time.monotonic()
    k0 = pet.stats.today()["keys"]
    for i in range(12):
        pet.on_key_down(now + i * 0.1, 0x41 + i, 0, 0)
    check(pet.stats.today()["keys"] - k0 == 12 and pet.stats.today()["best_combo"] >= 12, "gõ 12 phím: đếm 12, combo cao nhất 12")
    pet.care = wb.BreakTimer(now - 51 * 60); pet.care.last_active = now - 1
    pet.last_work = now; pet.last_care = now - 0.05
    pet.bubble = None; pet.mood = "work"
    pet.update_care(now)
    check(pet.reminder == "break" and pet.bubble and "đứng dậy" in pet.bubble[0] and pet.stretch_until > now,
          "đủ 50 phút: bong bóng nhắc + vươn vai")
    (lx, ly), _ = pet.paw_pos("L", now + 1)
    check(ly < 60, f"  hai tay giơ cao (tay trái ở y={ly:.0f})")

    class E: x_root = y_root = 0
    pet.drag_start(E())
    check(pet.reminder is None and pet.care.nags == 2, "  bấm vào linh vật: tắt lời nhắc")
    pet.st["care"]["water_on"] = True
    pet.care.last_water = now - 61 * 60
    pet.update_care(now + 1)
    check(pet.reminder == "water" and pet.water_until > now, "nhắc uống nước: hiện cốc nước trên bàn")
    w0 = pet.stats.today()["work_s"]
    pet.last_care = now; pet.update_care(now + 0.8)
    check(abs(pet.stats.today()["work_s"] - w0 - 0.8) < 0.01, "thời gian làm việc cộng đúng theo thời gian thực")
    pet.open_stats()
    pet.root.update()
    w = pet.stats_win
    check(w and w.values["keys"].cget("text").replace(".", "").isdigit(),
          f"cửa sổ Hôm nay mở được, hiện {w.values['keys'].cget('text')} phím, {w.values['work_s'].cget('text')}")
    check(len(w.chart.find_all()) >= 7 * 3, "  có biểu đồ 7 ngày")
    w.close()
    check(pet.stats_win is None, "  đóng cửa sổ")
    pet.open_settings(); pet.root.update()
    sw = pet.settings_win
    sw.cancel(close=True) if hasattr(sw, "cancel") else None
    pet.quit()
    check(os.path.exists(app.stats_path()), "thoát app: ghi stats.json")
    print(f"{sum(ok)}/{len(ok)} đạt")


pet.root.after(300, run_app)
pet.root.mainloop()
