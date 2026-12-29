"""Chạy app ở CHẾ ĐỘ CƠ BẢN (giả lập hệ điều hành chưa hỗ trợ đầy đủ, vd. macOS) ngay trên Windows.

Kiểm tra: app mở được, không tạo hook bàn phím, không có nhận biết âm thanh, menu có ghi chú,
khởi động cùng máy bị khoá, cửa sổ Tuỳ chỉnh mở/đóng được, vẽ đủ 4 linh vật không lỗi.
"""
import os, sys, tempfile
os.environ["THU_GO_PHIM_PLATFORM"] = "basic"
APP_DIR = sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, APP_DIR)
import cho_go_phim as app
app.SETTINGS_PATH = os.path.join(tempfile.mkdtemp(), "settings.json")   # không đụng cài đặt thật
ok = []
def check(c, l): ok.append(bool(c)); print(("PASS " if c else "FAIL ") + l)

check(app.platforms.NAME in ("basic", "macos") and not app.platforms.FULL, "đang ở chế độ cơ bản")
pet = app.Pet()
errors = []
pet.root.report_callback_exception = lambda *a: errors.append(a[1])

def run():
    check(pet.hook is None, "không tạo hook bàn phím")
    check(pet.audio.kind is None, "không nhận biết âm thanh")
    labels = [pet.menu.entrycget(i, "label") for i in range(pet.menu.index("end") + 1)
              if pet.menu.type(i) not in ("separator",)]
    check(app.platforms.NOTE in labels, "menu có dòng ghi chú chế độ cơ bản")
    check(not any("Tạm dừng theo dõi phím" in l for l in labels), "menu ẩn các mục cần nghe phím/âm thanh")
    check(app.AUTOSTART_SUPPORTED is False and app.set_autostart(True) is False, "khởi động cùng máy bị khoá")
    for k in app.SPECIES:
        pet.switch_species(k)
        for m in ("idle", "work", "music", "video"):
            pet.force_mood = m
            pet.draw(__import__("time").monotonic())
    pet.force_mood = None
    check(not errors, "vẽ đủ 4 linh vật x 4 tâm trạng không lỗi")
    pet.open_settings()
    pet.root.update()
    check(pet.settings_win is not None, "mở được cửa sổ Tuỳ chỉnh")
    pet.settings_win.save()
    check(pet.settings_win is None and os.path.exists(app.SETTINGS_PATH), "Lưu: ghi file cài đặt, đóng cửa sổ")
    pet.quit()
    check(not errors, "thoát không lỗi")
    print(f"{sum(ok)}/{len(ok)} đạt")

pet.root.after(400, run)
pet.root.mainloop()
