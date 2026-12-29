"""Kiểm thử logic "gõ sai" bằng chuỗi phím giả lập (thời gian giả, không bấm phím thật)."""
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
pet = app.Pet()
pet.stop_hook()
results = []

def reset():
    pet.fix_times.clear(); pet.hold_fix = None; pet.held.clear()
    pet.scratch_until = pet.recover_until = pet.nod_until = 0.0
    pet.clean_keys = 0; pet.bubble = None

def down(t, vk): pet.on_key_down(t, vk, 0, 0)
def up(t, vk):
    pet.held.discard(vk)

def check(cond, label):
    results.append(cond); print(("PASS " if cond else "FAIL ") + label)

BK, DEL, CTRL, Z, A = 0x08, 0x2E, 0xA2, 0x5A, 0x41

# 1) Bấm Backspace 4 lần trong 3 giây -> gãi đầu
reset(); t = 100.0
for i in range(4):
    down(t + i * 0.5, BK); up(t + i * 0.5 + 0.1, BK)
check(pet.scratch_until > t, "4 lần Backspace trong 3s -> gãi đầu")
check(pet.bubble and "gõ sai" in pet.bubble[0], "  hiện 'hic... gõ sai rồi'")

# 1b) 3 lần thì chưa, và lần thứ 4 sau >3s cũng không
reset(); t = 200.0
for i in range(3):
    down(t + i * 0.5, BK); up(t + i * 0.5 + 0.1, BK)
down(t + 5, BK); up(t + 5.1, BK)
check(pet.scratch_until == 0.0, "3 lần, lần 4 cách xa -> chưa gãi đầu")

# 2) Delete, Ctrl+Backspace, Ctrl+Z đều tính
reset(); t = 300.0
down(t, DEL); up(t + .1, DEL)
down(t + .3, CTRL); down(t + .4, BK); up(t + .5, BK)
down(t + .6, Z); up(t + .7, Z)
down(t + .8, Z); up(t + .9, Z); up(t + 1, CTRL)
check(pet.scratch_until > t, "Delete + Ctrl+Backspace + 2x Ctrl+Z -> gãi đầu")

# 2b) Z không có Ctrl là phím thường, không tính
reset(); t = 400.0
for i in range(5):
    down(t + i * 0.3, Z); up(t + i * 0.3 + 0.1, Z)
check(pet.scratch_until == 0.0, "Gõ chữ Z bình thường -> không tính là sửa")

# 3) Giữ đè Backspace > 0.6s -> gãi đầu
reset(); t = 500.0
down(t, BK)
pet.check_hold_fix(t + 0.4)
check(pet.scratch_until == 0.0, "Giữ Backspace 0.4s -> chưa")
pet.check_hold_fix(t + 0.7)
check(pet.scratch_until > t, "Giữ Backspace 0.7s -> gãi đầu")
up(t + 1, BK)

# 4) Sau khi gãi đầu, gõ trơn 12 phím -> "ổn rồi!" + gật gù
t = 510.0
for i in range(11):
    down(t + i * 0.2, A); up(t + i * 0.2 + 0.05, A)
check(pet.nod_until == 0.0, "11 phím trơn -> chưa khen")
down(t + 3, A); up(t + 3.05, A)
check(pet.nod_until > t and pet.bubble and "ổn rồi" in pet.bubble[0], "12 phím trơn -> 'ổn rồi!' + gật gù")

# 4b) Gõ trơn mà chưa từng sửa thì không khen
reset(); t = 600.0
for i in range(20):
    down(t + i * 0.2, A); up(t + i * 0.2 + 0.05, A)
check(pet.nod_until == 0.0, "Gõ trơn khi không sửa gì -> không khen vô cớ")

# 5) Ngưỡng chỉnh được
reset(); pet.st["beh"]["fix_count"] = 2; t = 700.0
down(t, BK); up(t + .1, BK); down(t + .3, BK); up(t + .4, BK)
check(pet.scratch_until > t, "Ngưỡng = 2 -> 2 lần đã gãi đầu")

# 6) Chế độ riêng tư -> không phản ứng
reset(); pet.st["privacy"] = True; pet.st["beh"]["fix_count"] = 4; t = 800.0
for i in range(5):
    down(t + i * 0.3, BK); up(t + i * 0.3 + 0.1, BK)
down(t + 3, BK); pet.check_hold_fix(t + 4)
check(pet.scratch_until == 0.0, "Chế độ riêng tư -> không phản ứng")

pet.root.destroy()
print(f"{sum(results)}/{len(results)} đạt")
