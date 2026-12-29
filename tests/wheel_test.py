"""Gửi sự kiện lăn chuột giả (qua Tk, không đụng chuột thật) để kiểm tra Shift / Ctrl+Shift / Ctrl."""
import sys
import os as _os, tempfile as _tf
APP_DIR = sys.argv[1] if len(sys.argv) > 1 else _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))
sys.path.insert(0, APP_DIR)
import cho_go_phim as app
class FakeAudio:
    enabled = True; kind = None; app = ""; level = 0.0; beat = 0.0; extra = {}
    def start(self): pass
    def stop(self): pass
app.platforms.AudioWatcher = lambda **kw: FakeAudio()
app.platforms.Tray = None   # không tạo biểu tượng khay trong lúc kiểm thử
app.save_settings = lambda s: None
pet = app.Pet(); pet.stop_hook()
ok = []
def check(c, l): ok.append(c); print(("PASS " if c else "FAIL ") + l)
SHIFT, CTRL = 0x1, 0x4
def wheel(delta, state):
    pet.c.event_generate("<MouseWheel>", delta=delta, state=state, x=100, y=100, when="now")
def run():
    pet.st["shape"].update(body=100, head=100); pet.st["fx"]["scale"] = 100
    wheel(-120, SHIFT); wheel(-120, SHIFT)
    check(pet.st["shape"]["body"] == 90, f"Shift + lăn xuống 2 nấc -> thân 90% (={pet.st['shape']['body']})")
    check(pet.bubble and pet.bubble[0] == "Thân 90%", "  hiện bong bóng 'Thân 90%'")
    wheel(120, SHIFT)
    check(pet.st["shape"]["body"] == 95, "Shift + lăn lên -> thân 95%")
    for _ in range(30): wheel(-120, SHIFT)
    check(pet.st["shape"]["body"] == app.BODY_RANGE[0], "không thấp hơn mức tối thiểu 65%")
    wheel(-120, CTRL | SHIFT)
    check(pet.st["shape"]["head"] == 95 and pet.st["fx"]["scale"] == 100, "Ctrl+Shift + lăn -> chỉ đổi cỡ đầu")
    wheel(-120, CTRL)
    check(pet.st["fx"]["scale"] == 95 and pet.st["shape"]["head"] == 95, "Ctrl + lăn -> vẫn là zoom")
    wheel(-120, 0)
    check(pet.st["fx"]["scale"] == 95 and pet.st["shape"]["body"] == 65, "lăn thường -> không đổi gì")
    pet.root.destroy()
    print(f"{sum(ok)}/{len(ok)} đạt")
pet.root.after(300, run); pet.root.mainloop()
