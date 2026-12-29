"""Biểu tượng dấu chân, vẽ bằng Python thuần (không cần file ảnh, không phụ thuộc hệ điều hành).

pixels(size) trả về danh sách hàng, mỗi hàng là các điểm (r, g, b, a). Vẽ ở độ phân giải gấp 4
rồi gộp lại để mép tròn mượt.
"""
import tkinter as tk

PAD = (227, 168, 87)      # màu đệm chân (giống lông chó vàng)
INK = (43, 34, 32)        # viền
_SS = 4                   # lấy mẫu dày để khử răng cưa

# Hình trong hệ toạ độ 0..1: (tâm x, tâm y, bán kính x, bán kính y)
_SHAPES = [
    (0.50, 0.66, 0.27, 0.23),   # đệm lớn
    (0.20, 0.40, 0.11, 0.14),   # 4 ngón
    (0.38, 0.22, 0.11, 0.14),
    (0.62, 0.22, 0.11, 0.14),
    (0.80, 0.40, 0.11, 0.14),
]
_BORDER = 0.06


def _inside(x, y, grow=0.0):
    for cx, cy, rx, ry in _SHAPES:
        if ((x - cx) / (rx + grow)) ** 2 + ((y - cy) / (ry + grow)) ** 2 <= 1:
            return True
    return False


def pixels(size=32):
    rows = []
    n = size * _SS
    for py in range(size):
        row = []
        for px in range(size):
            fill = edge = 0
            for sy in range(_SS):
                for sx in range(_SS):
                    x = (px * _SS + sx + 0.5) / n
                    y = (py * _SS + sy + 0.5) / n
                    if _inside(x, y):
                        fill += 1
                    elif _inside(x, y, _BORDER):
                        edge += 1
            total = fill + edge
            if not total:
                row.append((0, 0, 0, 0))
                continue
            t = fill / total
            rgb = tuple(int(PAD[i] * t + INK[i] * (1 - t)) for i in range(3))
            row.append(rgb + (int(255 * total / (_SS * _SS)),))
        rows.append(row)
    return rows


def photo(master, size=32, rows=None):
    """Ảnh cho tk (biểu tượng cửa sổ Tuỳ chỉnh). Điểm trong suốt để trống."""
    img = tk.PhotoImage(master=master, width=size, height=size)
    for y, row in enumerate(rows or pixels(size)):
        for x, (r, g, b, a) in enumerate(row):
            if a > 100:
                img.put(f"#{r:02x}{g:02x}{b:02x}", (x, y))
    return img
