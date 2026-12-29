# Thú Gõ Phím

Linh vật nằm trên desktop (chó, mèo, ngựa, rắn), gõ phím, cầm chuột và nghe nhạc cùng bạn.
Một app nhỏ cho vui: **nhẹ máy** (khoảng 35 MB RAM, CPU 1–2%), **không dùng mạng**, chỉ dùng thư viện có sẵn của Python.

## Chạy
- Windows: bấm đúp `chay.bat`, hoặc chạy `pythonw cho_go_phim.py`.
- Cần Python 3.9+ (có sẵn tkinter).

## Dùng
| Thao tác | Tác dụng |
|---|---|
| Kéo bằng chuột trái | Di chuyển |
| Bấm đúp | Mở **Tuỳ chỉnh** (4 tab, có xem trước) |
| Chuột phải | Menu: đổi linh vật, mẫu màu, kích thước, tạm dừng, thoát… |
| Ctrl + lăn chuột | Phóng to / thu nhỏ (25–200%) |
| Shift + lăn chuột | Thân thon / mập |
| Ctrl + Shift + lăn chuột | Cỡ đầu |

Tâm trạng tự đổi: thư giãn, làm việc (kính), nghe nhạc (tai nghe, nhún nhịp), vừa làm vừa nghe,
đang họp (mic, "suỵt"), xem video (bỏng ngô), ngủ. Phím đặc biệt: Ctrl+S, Enter, gõ sai (Backspace/Delete/Ctrl+Z).

## Quyền riêng tư
- Chỉ đọc **mã phím** để linh vật đập đúng phím, không ghép chữ, không lưu, không gửi đi đâu.
- Nhận biết nhạc/họp/video bằng danh sách app đang phát tiếng của Windows, không thu âm.
- Ghi xuống đĩa: `%APPDATA%\ChoGoPhim\settings.json`, và dòng registry `HKCU\...\Run` chỉ khi bật "Khởi động cùng Windows".

## Cấu trúc
| File | Nội dung |
|---|---|
| `cho_go_phim.py` | Khung chung: cửa sổ, bàn phím/chuột, tâm trạng, hiệu ứng, phụ kiện |
| `pets/*.py` | Hình dáng từng linh vật (thêm con mới = thêm 1 file + khai báo trong `pets/__init__.py`) |
| `settings_window.py` | Cửa sổ Tuỳ chỉnh |
| `keyhook.py` | Nghe phím toàn hệ thống (Windows) |
| `audio.py` | Nhận biết app đang phát tiếng (Windows Core Audio) |
| `tests/` | Kiểm thử hồi quy: `run_tests.bat` |

## Kiểm thử
`tests\run_tests.bat` chạy toàn bộ. Các test mở cửa sổ Tk thật trong vài giây, không bấm phím/chuột thật
và không ghi đè cài đặt của bạn.
