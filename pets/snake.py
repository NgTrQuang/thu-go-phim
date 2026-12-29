"""Rắn: thân cuộn sau bàn phím, MỔ ĐẦU xuống phím để gõ, CHÓP ĐUÔI quấn chuột, lè lưỡi chẻ đôi."""
import math
import random

from .base import INK, mix, pick

NAME = "Rắn"
DEFAULT_NAME = "Sún"
DEFAULT_PRESET = "Xanh lá"
PRESETS = {
    "Xanh lá":     dict(fur="#5cb85c", belly="#e6f4c8", pattern="#2f7d32", eye="#f2c14e", tongue="#e03131",
                        pattern_style="stripes"),
    "Vàng chanh":  dict(fur="#f5d33f", belly="#fff6c2", pattern="#c49a00", eye="#3b2416", tongue="#e03131",
                        pattern_style="diamonds"),
    "Đỏ san hô":   dict(fur="#e03131", belly="#ffe3e3", pattern="#212529", eye="#ffd43b", tongue="#343a40",
                        pattern_style="stripes"),
    "Tím":         dict(fur="#9775fa", belly="#f3f0ff", pattern="#5f3dc4", eye="#ffd43b", tongue="#e03131",
                        pattern_style="diamonds"),
    "Đen":         dict(fur="#343a40", belly="#868e96", pattern="#ced4da", eye="#ff922b", tongue="#e03131",
                        pattern_style="stripes"),
}
COLOR_FIELDS = [("Thân", "fur"), ("Bụng", "belly"), ("Hoa văn", "pattern"), ("Mắt", "eye"), ("Lưỡi", "tongue")]
OPTION_FIELDS = [
    ("radio", "pattern_style", "Hoa văn:", [("none", "Trơn"), ("stripes", "Sọc"), ("diamonds", "Kim cương")]),
]
REST = (150, 84)            # tâm đầu lúc ngồi yên
HEAD = (110, 52, 190, 116)
NECK = REST
LIMBS = False
SHH_POS = None
FIX_TEXT, OK_TEXT, PET_TEXT, COMBO_TEXT, BURST_TEXT = "sss... gõ sai rồi", "ổn rồi sss~", "sss~ ♥", "SSSSS!", "bụp!"
COILS = ((150, 166, 64, 26), (150, 188, 80, 32))  # (cx, cy, rx, ry) vòng sau, vòng trước
POPCORN_DX = 64     # để hộp bỏng ngô sang bên phải, khỏi bị cổ che


def random_look():
    fur = pick("#5cb85c", "#f5d33f", "#e03131", "#9775fa", "#343a40", "#20c997", "#fd7e14", "#868e96")
    return dict(fur=fur, belly=mix(fur, "#ffffff", random.uniform(0.6, 0.85)),
                pattern=pick(mix(fur, "#000000", 0.45), "#212529", "#ffd43b", "#f8f9fa"),
                eye=pick("#f2c14e", "#ffd43b", "#ff922b", "#3b2416"), tongue=pick("#e03131", "#c2255c"),
                pattern_style=pick("none", "stripes", "diamonds", "stripes"))


def head_pos(p, c):
    """Vị trí đầu: mổ xuống phím đang gõ, rũ xuống khi ngủ, lắc đầu khi gõ sai."""
    target = p.strike_target(c.now)
    if target:
        x, y = target[0], target[1] - 20
    elif c.asleep:
        x, y = REST[0], REST[1] + 20
    else:
        x, y = REST
    if c.scratching:
        x += math.sin(c.now * 30) * 6
    return x, y


def neck(p, c):
    return head_pos(p, c)


def _pattern_on_coil(p, c, cx, cy, rx, ry):
    """Hoa văn chạy dọc theo nửa trên của vòng thân."""
    style, col = c.lk["pattern_style"], c.lk["pattern"]
    if style == "none":
        return
    for i in range(1, 8):
        th = math.pi * i / 8
        x, y = cx + rx * math.cos(th), cy - ry * math.sin(th)
        nx, ny = math.cos(th) * ry, -math.sin(th) * rx
        n = math.hypot(nx, ny) or 1
        nx, ny = nx / n, ny / n
        if style == "stripes":
            p.line(x - nx * 10, y - ny * 10, x + nx * 10, y + ny * 10, fill=col, width=5, capstyle="round")
        else:
            p.poly(x - nx * 8, y - ny * 8, x + ny * 6, y - nx * 6, x + nx * 8, y + ny * 8, x - ny * 6, y + nx * 6,
                   fill=col, outline="")


def draw_back(p, c):
    """Thân cuộn thành 2 vòng ống (nhìn từ phía trước), lõi tối như bóng đổ."""
    lk = c.lk
    p.tag = "body"
    wiggle = math.sin(c.now * 10) * 2 if c.typing else c.beat * 3
    shadow = mix(lk["fur"], "#000000", 0.45)
    for i, (cx, cy, rx, ry) in enumerate(COILS):
        cy += wiggle * (1 if i else -1)
        p.oval(cx - rx, cy - ry, cx + rx, cy + ry, fill=shadow, outline=INK, width=30)
        p.oval(cx - rx, cy - ry, cx + rx, cy + ry, fill="", outline=lk["fur"], width=24)
        p.line(cx - rx * 0.6, cy + ry * 0.92, cx, cy + ry * 1.05, cx + rx * 0.6, cy + ry * 0.92, smooth=True,
               fill=lk["belly"], width=8, capstyle="round")
        _pattern_on_coil(p, c, cx, cy, rx, ry)
    p.tag = None


def draw_head(p, c):
    pass  # đầu rắn vẽ ở draw_front (sau bàn phím) để còn mổ xuống phím


def _tail(p, c):
    lk, now = c.lk, c.now
    x0 = 150 - 84 * c.bw
    if now < p.mouse_until:  # chóp đuôi quấn lấy chuột
        mx, my = p.mouse_center()
        pts = (x0, 198, (x0 + mx) / 2, 204, mx + 10, my - 14, mx - 6, my - 18, mx - 12, my - 6)
    else:
        sw = math.sin(now * (6 if c.happy else 1.5)) * (6 if c.happy else 3)
        pts = (x0, 196, x0 - 22, 188, x0 - 28 + sw, 170, x0 - 16 + sw, 162)
    p.line(*pts, smooth=True, width=17, fill=INK, capstyle="round")
    p.line(*pts, smooth=True, width=12, fill=lk["fur"], capstyle="round")


def draw_front(p, c):
    lk, now = c.lk, c.now
    fur, belly = lk["fur"], lk["belly"]
    _tail(p, c)
    hx, hy = head_pos(p, c)
    # Cổ: từ vòng thân vươn lên tới đầu
    base = (150, 160)
    mid = ((base[0] + hx) / 2 + (hx - 150) * 0.15, (base[1] + hy) / 2 + 10)
    p.line(*base, *mid, hx, hy + 12, smooth=True, width=32, fill=INK, capstyle="round")
    p.line(*base, *mid, hx, hy + 12, smooth=True, width=27, fill=fur, capstyle="round")
    p.line(*base, *mid, hx, hy + 12, smooth=True, width=11, fill=belly, capstyle="round")

    # Đầu (vẽ ở vị trí nghỉ rồi dời tới chỗ cần)
    p.tag = "head"
    p.oval(*HEAD[:2], HEAD[2], HEAD[3] - 4, fill=fur, outline=INK, width=2)
    p.oval(122, 92, 178, 112, fill=belly, outline="")
    if lk["pattern_style"] == "diamonds":
        p.poly(150, 57, 157, 64, 150, 71, 143, 64, fill=lk["pattern"], outline="")
    elif lk["pattern_style"] == "stripes":
        for x in (140, 150, 160):
            p.line(x, 57, x, 66, fill=lk["pattern"], width=4, capstyle="round")
    p.draw_eyes(c, (130, 170), 78, 8, 9, pupil="slit")
    p.draw_blush(c, (122, 178), 94)
    p.draw_glasses(c, (130, 170), 78, r=12)
    for x in (144, 156):
        p.oval(x - 1.5, 98.5, x + 1.5, 101.5, fill=INK, outline="")
    p.line(136, 104, 150, 108, 164, 104, smooth=True, fill=INK, width=2)
    flick = (now * 1.3) % 1 < 0.25 or c.petting or c.mood == "music"
    if flick and c.mood != "call":
        tg = lk["tongue"]
        p.line(150, 108, 150, 123, fill=tg, width=3, capstyle="round")
        p.line(150, 122, 145, 130, fill=tg, width=2.5, capstyle="round")
        p.line(150, 122, 155, 130, fill=tg, width=2.5, capstyle="round")
    p.draw_sweat(c, 184, 60)
    p.draw_hat(c, cx=150, top=32, band_y=50, hw=34, bow=(176, 58))
    p.draw_headphones(c, band=(110, 88, 112, 50, 150, 38, 188, 50, 190, 88), cups=(96, 180), cup_y=(62, 104),
                      cup_w=24, mic=(102, 104, 112, 116, 132, 112), mic_end=(130, 112))
    dx, dy = hx - REST[0], hy - REST[1]
    if dx or dy:
        p.c.move("head", dx * p.S, dy * p.S)
    p.tag = None
