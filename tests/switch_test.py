"""Kiểm thử đổi linh vật: mỗi con giữ cài đặt riêng, lưu/nạp lại file, Huỷ trả về đúng."""
import sys, json, copy, os, tempfile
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
tmp = os.path.join(tempfile.mkdtemp(), "settings.json")
app.SETTINGS_PATH = tmp                     # dùng file tạm, không đụng cài đặt thật
app.set_autostart = lambda on: True
ok = []
def check(c, l): ok.append(c); print(("PASS " if c else "FAIL ") + l)
pet = app.Pet(); pet.stop_hook()
def run():
    st = pet.st
    st["name"] = "Lu"; st["shape"]["body"] = 80; st["look"]["fur"] = "#123456"
    pet.switch_species("cat")
    check(st["species"] == "cat" and st["name"] == "Mimi" and st["shape"]["body"] == 100, "đổi sang mèo: tên/vóc dáng mặc định của mèo")
    check(set(st["look"]) == set(app.SPECIES["cat"].PRESETS["Mướp xám"]), "  mèo có bộ màu riêng (sọc, mảng màu, mắt 2...)")
    st["name"] = "Mướp"; st["look"]["fur"] = "#abcdef"
    pet.switch_species("dog")
    check(st["name"] == "Lu" and st["shape"]["body"] == 80 and st["look"]["fur"] == "#123456", "đổi lại chó: giữ nguyên tên Lu, thân 80%, màu đã chỉnh")
    pet.switch_species("cat")
    check(st["name"] == "Mướp" and st["look"]["fur"] == "#abcdef", "đổi lại mèo: giữ tên Mướp + màu đã chỉnh")
    for k in ("horse", "snake"):
        pet.switch_species(k)
        check(st["species"] == k, f"đổi sang {app.SPECIES[k].NAME}")
    app.save_settings(st)
    loaded = app.load_settings()
    check(loaded["species"] == "snake" and loaded["saved"]["cat"]["name"] == "Mướp" and loaded["saved"]["dog"]["shape"]["body"] == 80,
          "lưu file rồi nạp lại: đủ cả 4 linh vật")
    # file hỏng / sai kiểu dữ liệu không làm app lỗi
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump({"species": "rồng", "look": {"fur": "đỏ"}, "saved": {"cat": {"look": {"fur": 5}}}, "fx": {"scale": 9999}}, f)
    bad = app.load_settings()
    check(bad["species"] == "dog" and app.is_color(bad["look"]["fur"]) and bad["fx"]["scale"] == app.SCALE_MAX, "file cài đặt sai -> tự sửa về giá trị hợp lệ")
    # cửa sổ Tuỳ chỉnh: đổi linh vật rồi Huỷ
    pet.switch_species("horse")
    pet.open_settings(); sw = pet.settings_win
    before = copy.deepcopy(pet.st)
    pet.switch_species("cat")
    check(sw.built_species == "cat", "cửa sổ Tuỳ chỉnh dựng lại ô màu theo mèo")
    sw.randomize()
    check(set(pet.st["look"]) == set(app.SPECIES["cat"].PRESETS["Mướp xám"]), "  Ngẫu nhiên tạo đúng bộ màu của mèo")
    sw.cancel(close=True)
    check(pet.st == before and pet.st["species"] == "horse", "Huỷ -> trở về ngựa như lúc mở cửa sổ")
    pet.root.destroy()
    print(f"{sum(ok)}/{len(ok)} đạt")
pet.root.after(300, run); pet.root.mainloop()
