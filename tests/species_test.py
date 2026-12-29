"""Chụp từng linh vật ở nhiều tâm trạng, ghép thành 1 ảnh/linh vật."""
import sys, time
import os as _os, tempfile as _tf
APP_DIR = sys.argv[1] if len(sys.argv) > 1 else _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))
sys.path.insert(0, APP_DIR); out = sys.argv[2] if len(sys.argv) > 2 else _tf.mkdtemp(prefix='thu_go_phim_')
import cho_go_phim as app
from PIL import Image, ImageDraw, ImageGrab

class FakeAudio:
    enabled = True; kind = None; app = ""; level = 0.0; beat = 0.0; extra = {}
    def start(self): pass
    def stop(self): pass
app.platforms.AudioWatcher = lambda **kw: FakeAudio()
app.platforms.Tray = None   # không tạo biểu tượng khay trong lúc kiểm thử
app.save_settings = lambda s: None
pet = app.Pet(); pet.stop_hook(); pet.process_pointer = lambda now: None
pet.st["acc"]["hat"] = "none"

MOODS = ["idle", "work", "music", "workmusic", "call", "video", "sleep", "typo", "mouse"]
jobs = [(sp, m) for sp in app.SPECIES for m in MOODS]
shots = {}

def setup(sp, mood):
    if pet.st["species"] != sp:
        pet.switch_species(sp)
    now = time.monotonic()
    pet.reset_transient(now)
    pet.held.clear(); pet.key_times.clear()
    pet.last_work = now - 100; pet.last_input = now - (100 if mood == "sleep" else 5)
    pet.force_mood = {"typo": "work", "mouse": "work"}.get(mood, mood)
    if mood in ("work", "workmusic"):
        pet.last_work = now; pet.key_times.extend([now] * 20); pet.combo = 41
        pet.on_key_down(now, 0x41, 0x1E, 0)     # chữ A (bên phải màn hình)
    if mood == "typo":
        pet.on_key_down(now, 0x08, 0x0E, 0); pet.trigger_fix(now)
    if mood == "mouse":
        pet.mouse_until = now + 5; pet.mouse_off = [5.0, -3.0]
    if mood == "workmusic":
        pet.say("♪ vibing~", 5)
    if mood == "call":
        pet.next_shh = 0

def grab(sp, mood):
    r = pet.root; r.update()
    x, y, w, h = r.winfo_rootx(), r.winfo_rooty(), r.winfo_width(), r.winfo_height()
    shots[(sp, mood)] = ImageGrab.grab((x, y, x + w, y + h), all_screens=True)

def step(i=0):
    if i:
        grab(*jobs[i - 1])
    if i == len(jobs):
        for sp in app.SPECIES:
            ims = [shots[(sp, m)] for m in MOODS]; w, h = ims[0].size
            sheet = Image.new("RGB", (w * 5, (h + 18) * 2), "white"); d = ImageDraw.Draw(sheet)
            for j, (m, im) in enumerate(zip(MOODS, ims)):
                x0, y0 = (j % 5) * w, (j // 5) * (h + 18)
                sheet.paste(im, (x0, y0 + 18)); d.text((x0 + 4, y0 + 3), m, fill="black")
            sheet.save(f"{out}/species_{sp}.png")
        pet.root.destroy(); return
    setup(*jobs[i])
    pet.root.after(350, lambda: step(i + 1))

pet.root.after(400, step); pet.root.mainloop()
print("done", len(shots))
