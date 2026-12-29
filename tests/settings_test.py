"""Mở cửa sổ Tuỳ chỉnh, chụp từng tab, thử các chức năng, rồi kiểm tra Huỷ trả về đúng."""
import sys, time, copy
import os as _os, tempfile as _tf
APP_DIR = sys.argv[1] if len(sys.argv) > 1 else _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))
sys.path.insert(0, APP_DIR)
out = sys.argv[2] if len(sys.argv) > 2 else _tf.mkdtemp(prefix='thu_go_phim_')
import cho_go_phim as app
from PIL import ImageGrab
from tkinter import ttk

class FakeAudio:
    enabled = True; kind = None; app = ""; level = 0.0; beat = 0.0; extra = {}
    def start(self): pass
    def stop(self): pass

app.platforms.AudioWatcher = lambda **kw: FakeAudio()
app.platforms.Tray = None   # không tạo biểu tượng khay trong lúc kiểm thử
app.save_settings = lambda s: None
app.set_autostart = lambda on: True
pet = app.Pet()
pet.stop_hook()
pet.process_pointer = lambda now: None
errors = []

def grab_win(w, name):
    w.update()
    x, y, ww, hh = w.winfo_rootx(), w.winfo_rooty(), w.winfo_width(), w.winfo_height()
    ImageGrab.grab((x - 8, y - 32, x + ww + 8, y + hh + 8), all_screens=True).save(f"{out}/set_{name}.png")

def find_nb(w):
    for c in w.winfo_children():
        if isinstance(c, ttk.Notebook):
            return c
        r = find_nb(c)
        if r:
            return r

steps = []
def run():
    pet.switch_species("dog")   # test dùng mẫu của chó (chỉ trong bộ nhớ, save_settings đã bị tắt)
    pet.open_settings()
    sw = pet.settings_win
    original = copy.deepcopy(pet.st)
    nb = find_nb(sw.win)
    steps.extend([
        lambda: (nb.select(0), sw.mood_var.set("Làm việc"), sw.on_mood()),
        lambda: grab_win(sw.win, "tab1"),
        lambda: (nb.select(1), sw.mood_var.set("Nghe nhạc"), sw.on_mood()),
        lambda: grab_win(sw.win, "tab2"),
        lambda: (nb.select(2),),
        lambda: grab_win(sw.win, "tab3"),
        lambda: (nb.select(3),),
        lambda: grab_win(sw.win, "tab4"),
        # đổi phụ kiện + ngẫu nhiên, xem kết quả
        lambda: (random_and_acc(sw), nb.select(0), sw.mood_var.set("Vừa làm vừa nghe nhạc"), sw.on_mood()),
        lambda: grab_win(sw.win, "custom"),
        lambda: (pet.apply_preset("Đốm"),),
        lambda: check(pet.st["look"] == app.SPECIES["dog"].PRESETS["Đốm"], "apply preset"),
        lambda: (sw.cancel(close=False),),
        lambda: check(pet.st == original, "cancel restores"),
        lambda: (sw.close(),),
        lambda: check(pet.settings_win is None and pet.force_mood is None, "close cleans up"),
        lambda: finish(),
    ])
    pet.root.after(600, next_step)

def random_and_acc(sw):
    import random
    random.seed(7)
    sw.randomize()
    a = pet.st["acc"]
    a.update(hat="beanie", hat_color="#5c7cfa", charm="tag", glasses="square", hp_color="#63e6be")
    pet.st["name"] = "Lu"
    sw.reload()
    check(pet.st["preset"] == "", "randomize marks custom")

def check(cond, label):
    print(("PASS " if cond else "FAIL ") + label)
    if not cond:
        errors.append(label)

def finish():
    pet.root.destroy()

def next_step():
    if steps:
        steps.pop(0)()
        pet.root.after(500, next_step)

pet.root.after(300, run)
pet.root.mainloop()
print("errors:", errors)
