# Thú Gõ Phím

<p align="center"><img src="docs/images/1_bia.png" width="560" alt="Thú Gõ Phím: chó, mèo, ngựa, rắn gõ phím trên desktop"></p>

Linh vật nằm trên desktop Windows (chó, mèo, ngựa, rắn) **gõ phím, cầm chuột, nghe nhạc cùng bạn**:
đeo kính khi bạn làm việc, đeo tai nghe nhún theo nhạc, cầm mic khi bạn họp, mặc đồ theo ngày lễ,
nhắc bạn nghỉ giải lao. Một app nhỏ cho vui:
- **Nhẹ máy:** khoảng 35 MB RAM, CPU dưới 1% cả máy khi làm việc bình thường, gần 0% khi ẩn.
- **Không dùng mạng**, không quảng cáo, không thu thập gì. Chỉ đọc mã phím để linh vật đập đúng phím, không ghép chữ, không lưu chữ.
- Mã nguồn chỉ dùng thư viện có sẵn của Python (tkinter, ctypes).

| | |
|---|---|
| <img src="docs/images/2_tam_trang.png" alt="Tâm trạng: làm việc, nghe nhạc, họp, xem video, ngủ"> | <img src="docs/images/3_ngay_le.png" alt="Ngày lễ: Tết, Năm mới, Trung thu, Halloween, Noel, sinh nhật"> |
| <img src="docs/images/4_tuy_chinh.png" alt="Tuỳ chỉnh màu lông và phụ kiện"> | <img src="docs/images/5_cham_ban.png" alt="Nhắc nghỉ, uống nước và thống kê Hôm nay"> |

## Tải về và chạy (người dùng)
1. Vào mục **[Releases](https://github.com/NgTrQuang/thu-go-phim/releases/latest)** của repo
   (hoặc mục *Tags* → chọn phiên bản mới nhất).
2. Ở phần **Assets**, tải **`ThuGoPhim.exe`** (một file khoảng 9 MB, Windows 10/11).
3. **Bỏ chặn file một lần** (vì file chưa có chữ ký số, Windows chặn file tải từ Internet):
   chuột phải vào `ThuGoPhim.exe` → **Properties** → tab *General* → tick ô **Unblock** ở dưới cùng → **OK**.
   Hoặc mở PowerShell và chạy (đổi đường dẫn nếu bạn lưu file chỗ khác):
   ```powershell
   Unblock-File "$env:USERPROFILE\Downloads\ThuGoPhim.exe"
   ```
4. Bấm đúp để chạy. **Không cần cài Python** hay thứ gì khác; có thể để file ở đâu cũng được.

### Nếu hiện "Windows protected your PC"
Đó là Microsoft Defender SmartScreen: file chưa có chữ ký số và chưa nhiều người tải nên chưa được "tin".
- Có dòng chữ **More info**: bấm vào đó → bấm **Run anyway**.
- **Chỉ có nút "Don't run"** (không có Run anyway): máy đang bật chế độ chặn hẳn
  (*Windows Security → App & browser control → Reputation-based protection → Check apps and files = Block*).
  Bấm Don't run, rồi làm bước 3 (**Unblock**) ở trên và mở lại. Cách này chỉ bỏ chặn đúng file này,
  không cần tắt chế độ bảo vệ của Windows.
- Muốn chắc file không bị sửa: so mã SHA-256 ghi trong trang phát hành với
  `Get-FileHash "$env:USERPROFILE\Downloads\ThuGoPhim.exe"` (PowerShell). File được GitHub Actions
  đóng gói tự động từ đúng mã nguồn của tag đó.

Linh vật hiện ở góc dưới bên phải màn hình, kèm biểu tượng dấu chân ở khay (cạnh đồng hồ).
- **Muốn tự chạy khi bật máy:** bấm đúp linh vật → Tuỳ chỉnh → Hành vi → "Khởi động cùng Windows" → Lưu.
- **Thoát:** chuột phải vào linh vật (hoặc biểu tượng khay) → Thoát.
- **Gỡ bỏ:** tắt "Khởi động cùng Windows" (nếu đã bật), thoát app, xoá file `ThuGoPhim.exe`
  và thư mục `%APPDATA%\ChoGoPhim` (chứa cài đặt và thống kê).

Mở lại app khi đang chạy sẽ không tạo linh vật thứ hai, mà làm linh vật đang ẩn hiện lên.

## Dành cho dev (chạy từ mã nguồn, tự chỉnh theo ý)
Cần **Python 3.9 trở lên có tkinter** (bản cài từ python.org đã có sẵn). Không cần cài thêm gói nào để chạy.

```bat
git clone https://github.com/NgTrQuang/thu-go-phim.git
cd thu-go-phim
python cho_go_phim.py
```
- Hoặc bấm đúp `chay.bat` (chạy bằng `pythonw`, không hiện cửa sổ console).
- Sửa code rồi chạy lại là thấy ngay. Nếu đang mở bản `.exe`, thoát nó trước (app chỉ cho chạy một bản).
- Muốn thêm linh vật: thêm một file trong `pets/` (xem `pets/dog.py`) và khai báo trong `pets/__init__.py`.
- Kiểm thử: `tests\run_tests.bat` (xem mục Kiểm thử bên dưới).

### Tự đóng gói thành .exe
Bấm đúp `build.bat` (hoặc `python tools\build.py`). Cần PyInstaller lúc đóng gói: `pip install pyinstaller`.
Kết quả ở `dist\ThuGoPhim.exe`, kèm kích thước và mã SHA-256 in ra cuối.

### Phát hành phiên bản mới
Đẩy một tag dạng `vX.Y.Z` lên GitHub, workflow `.github/workflows/release.yml` sẽ tự đóng gói
`ThuGoPhim.exe` trên máy Windows của GitHub và đính vào mục Releases:
```bat
git tag -a v1.0.1 -m "Thú Gõ Phím 1.0.1"
git push origin v1.0.1
```

## Dùng
| Thao tác | Tác dụng |
|---|---|
| Kéo bằng chuột trái | Di chuyển |
| Bấm đúp | Mở **Tuỳ chỉnh** (4 tab, có xem trước) |
| Chuột phải | Menu: đổi linh vật, mẫu màu, kích thước, tạm dừng, thoát… |
| Ctrl + lăn chuột | Phóng to / thu nhỏ (25–200%) |
| Shift + lăn chuột | Thân thon / mập |
| Ctrl + Shift + lăn chuột | Cỡ đầu |
| **Biểu tượng dấu chân ở khay** (cạnh đồng hồ) | Bấm trái: ẩn / hiện linh vật. Bấm phải: menu nhanh (Tuỳ chỉnh, Đưa về góc màn hình, Tạm dừng, Thoát) |

Khi ẩn, app thôi vẽ và thôi nghe phím (gần như không tốn CPU).
**Tự ẩn khi có app toàn màn hình** (xem phim, trình chiếu, chơi game) trên cùng màn hình với linh vật,
hiện lại khi thoát; cửa sổ phóng to bình thường không tính. Tắt trong menu hoặc Tuỳ chỉnh → Hành vi. Trên Windows 11, biểu tượng mới
có thể nằm trong mục "^" (biểu tượng ẩn): kéo nó ra thanh tác vụ để luôn thấy.

Tâm trạng tự đổi: thư giãn, làm việc (kính), nghe nhạc (tai nghe, nhún nhịp), vừa làm vừa nghe,
đang họp (mic, "suỵt"), xem video (bỏng ngô), ngủ. Phím đặc biệt: Ctrl+S, Enter, gõ sai (Backspace/Delete/Ctrl+Z).

## Ngày lễ & giờ trong ngày
| Khi nào | Linh vật |
|---|---|
| Năm mới (31/12–1/1) | Mũ tiệc, pháo hoa sau lưng |
| Tết Nguyên Đán (30 Tết–mùng 3) | Khăn đỏ, bao lì xì trên bàn |
| Trung thu (14–15/8 âm lịch) | Đèn ông sao |
| Halloween (31/10) | Đội bí ngô |
| Noel (20–26/12) | Mũ Noel |
| Sinh nhật bạn (nhập ngày/tháng trong Tuỳ chỉnh) | Mũ tiệc, bánh kem có nến, hoa giấy |
| 5h–9h | Cốc cà phê bốc khói, chào buổi sáng |
| 11h30–13h | Hộp cơm, "ăn trưa chưa?" |
| 23h–5h | Mắt díp, ngáp, nhắc đi ngủ (tối đa 1 lần / 30 phút) |

Âm lịch tính bằng thuật toán thiên văn cho lịch Việt Nam (`occasions.py`), không cần mạng.
Bật/tắt và xem thử từng dịp: Tuỳ chỉnh → Hiệu ứng, và ô "Xem thử dịp" dưới khung xem trước.

## Nhắc nghỉ ngơi & thống kê "Hôm nay"
- **Nhắc nghỉ** (mặc định bật, 50 phút): làm liên tục đủ số phút thì linh vật vươn vai, "đứng dậy đi lại chút nhé".
  Vẫn làm tiếp thì nhắc lại một lần sau 10 phút rồi thôi. Ngừng dùng máy từ 5 phút trở lên thì đếm lại từ đầu.
- **Nhắc uống nước** (mặc định tắt, 60 phút): cốc nước hiện trên bàn.
- Không nhắc khi đang họp. Bấm vào linh vật để tắt lời nhắc; menu chuột phải → "Tạm tắt nhắc nghỉ 1 giờ".
- Chỉnh ở Tuỳ chỉnh → Hành vi → Nhắc nghỉ ngơi.
- **Hôm nay…** (menu chuột phải hoặc khay): số phím, thời gian làm việc, nghe nhạc, combo cao nhất,
  số lần nghỉ, số lần được xoa đầu, biểu đồ 7 ngày. Lưu ở `stats.json` cạnh file cài đặt: chỉ các con số
  theo ngày (30 ngày gần nhất), không lưu phím hay chữ nào. Ghi đĩa mỗi 5 phút và khi thoát.

## Quyền riêng tư
- Chỉ đọc **mã phím** để linh vật đập đúng phím, không ghép chữ, không lưu, không gửi đi đâu.
- Nhận biết nhạc/họp/video bằng danh sách app đang phát tiếng của Windows, không thu âm.
- Ghi xuống đĩa: `%APPDATA%\ChoGoPhim\settings.json` (cài đặt), `stats.json` (các con số thống kê theo ngày), và dòng registry `HKCU\...\Run` chỉ khi bật "Khởi động cùng Windows".

## Cấu trúc
| File | Nội dung |
|---|---|
| `cho_go_phim.py` | Khung chung: cửa sổ, bàn phím/chuột, tâm trạng, hiệu ứng, phụ kiện |
| `pets/*.py` | Hình dáng từng linh vật (thêm con mới = thêm 1 file + khai báo trong `pets/__init__.py`) |
| `settings_window.py` | Cửa sổ Tuỳ chỉnh |
| `scene.py` | Vẽ tăng dần: chỉ cập nhật những hình thay đổi giữa hai khung (giảm mạnh CPU) |
| `icon.py` | Biểu tượng dấu chân vẽ bằng code (dùng cho khay và cửa sổ Tuỳ chỉnh) |
| `wellbeing.py` | Nhắc nghỉ ngơi, đếm số liệu trong ngày |
| `stats_window.py` | Cửa sổ "Hôm nay" |
| `occasions.py` | Lịch âm, chọn dịp lễ và giờ trong ngày |
| `keymap.py` | Tên phím và vị trí phím trên bàn phím vẽ (không phụ thuộc hệ điều hành) |
| `platforms/` | **Mọi phần phụ thuộc hệ điều hành**. `windows.py` (đầy đủ: `win_keyhook.py` nghe phím, `win_audio.py` nhận biết app phát tiếng, `win_tray.py` biểu tượng khay, `win_fullscreen.py` nhận biết app toàn màn hình), `basic.py` (chế độ cơ bản cho hệ khác) |
| `tools/build.py`, `build.bat` | Đóng gói thành `dist\ThuGoPhim.exe` (tạo biểu tượng .ico từ `icon.py`) |
| `docs/images/` | Ảnh minh hoạ trong README (vẽ từ chính code vẽ của app; số liệu ở ảnh "Hôm nay" là số mẫu) |
| `tests/` | Kiểm thử hồi quy: `run_tests.bat` |

## Hệ điều hành
| | Windows | macOS / Linux |
|---|---|---|
| Linh vật, kéo thả, theo chuột, Tuỳ chỉnh | ✔ | ✔ (chế độ cơ bản) |
| Nghe phím toàn hệ thống | ✔ | chưa |
| Nhận biết nhạc / họp / video | ✔ | chưa |
| Khởi động cùng máy | ✔ | chưa |
| Biểu tượng khay / thanh menu | ✔ | chưa |
| Tự ẩn khi có app toàn màn hình | ✔ | chưa |

Chế độ cơ bản **chưa được chạy thử trên máy Mac/Linux thật**. Chạy thử nó ngay trên Windows:
`set THU_GO_PHIM_PLATFORM=basic` rồi `python cho_go_phim.py`.

## Kiểm thử
`tests\run_tests.bat` chạy toàn bộ (gồm `basic_test.py`: giả lập chế độ cơ bản, `scene_test.py`: vẽ tăng dần phải giống hệt vẽ lại từ đầu, `tray_test.py`: biểu tượng khay, `fullscreen_test.py`: tự ẩn — màn hình chớp đen khoảng 4 giây, `package_test.py`: đóng gói, `fun_test.py`: ngày lễ & giờ trong ngày, `care_test.py`: nhắc nghỉ & thống kê). Các test mở cửa sổ Tk thật trong vài giây, không bấm phím/chuột thật
và không ghi đè cài đặt của bạn.
