"""Chó: tai cụp/dựng, mõm, vẫy đuôi, thè lưỡi."""
import math
import random

from .base import INK, PAD, PINK, mirror, mix, pick

NAME = "Chó"
DEFAULT_NAME = "Cún"
DEFAULT_PRESET = "Vàng"
PRESETS = {
    "Vàng":      dict(fur="#e3a857", belly="#f7dcae", ear="#c98a3c", spot="#c98a3c", eye="#3b2416",
                      nose="#1f1a1a", tongue="#ff7a90", ears="floppy", spots=False, blaze=False, white_paws=False),
    "Đốm":       dict(fur="#fafafa", belly="#ffffff", ear="#2b2b2b", spot="#2b2b2b", eye="#3b2416",
                      nose="#1f1a1a", tongue="#ff7a90", ears="floppy", spots=True, blaze=False, white_paws=True),
    "Nâu":       dict(fur="#8b5a3c", belly="#c9a07f", ear="#5e3b26", spot="#5e3b26", eye="#3b2416",
                      nose="#1f1a1a", tongue="#ff7a90", ears="floppy", spots=False, blaze=False, white_paws=False),
    "Cam trắng": dict(fur="#e8873a", belly="#fff7ee", ear="#e8873a", spot="#b5601f", eye="#3b2416",
                      nose="#1f1a1a", tongue="#ff7a90", ears="up", spots=False, blaze=True, white_paws=True),
    "Xám trắng": dict(fur="#7d838c", belly="#f4f4f6", ear="#5d636b", spot="#4f545b", eye="#5aaee6",
                      nose="#1f1a1a", tongue="#ff7a90", ears="up", spots=False, blaze=True, white_paws=True),
}
COLOR_FIELDS = [("Lông", "fur"), ("Bụng / mõm", "belly"), ("Tai", "ear"), ("Đốm", "spot"),
                ("Mắt", "eye"), ("Mũi", "nose"), ("Lưỡi", "tongue")]
OPTION_FIELDS = [
    ("radio", "ears", "Kiểu tai:", [("floppy", "Cụp"), ("up", "Dựng")]),
    ("checks", "Hoa văn:", [("spots", "Đốm"), ("blaze", "Vệt trắng giữa mặt")]),
    ("radio", "white_paws", "Bàn chân:", [(False, "Cùng màu lông"), (True, "Màu bụng (trắng)")]),
]
HEAD = (85, 25, 215, 130)   # vùng đầu lúc đứng yên (để nhận xoa đầu)
NECK = (150, 128)           # tâm khi phóng to/thu nhỏ đầu
LIMBS = True
SHH_POS = (138, 116)        # chân che miệng khi đang họp
FIX_TEXT, OK_TEXT, PET_TEXT, COMBO_TEXT, BURST_TEXT = "hic... gõ sai rồi", "ổn rồi! ✔", "gâu~ ♥", "gâu gâu!", "bụp!"

FUR_TONES = ["#e3a857", "#f2d2a2", "#8b5a3c", "#2e2a2b", "#fafafa", "#c8743c", "#9aa0a8", "#d9b38c", "#5a4032"]


def random_look():
    fur = random.choice(FUR_TONES)
    return dict(
        fur=fur, belly=mix(fur, "#ffffff", random.uniform(0.55, 0.85)),
        ear=mix(fur, "#000000", random.uniform(0.1, 0.4)) if random.random() < 0.7 else pick("#2b2b2b", "#5e3b26"),
        spot=pick("#2b2b2b", "#5e3b26", mix(fur, "#000000", 0.45)),
        eye=pick("#3b2416", "#5a3a22", "#3b2416", "#5aaee6", "#6b8e23"),
        nose=pick("#1f1a1a", "#1f1a1a", "#7a4b3a"), tongue=pick("#ff7a90", "#ff8fa3", "#f06595"),
        ears=pick("floppy", "floppy", "up"), spots=random.random() < 0.25, blaze=random.random() < 0.35,
        white_paws=random.random() < 0.4)


def draw_back(p, c):
    lk = c.lk
    fur = lk["fur"]
    speed = 16 if c.petting else 9 if c.typing else 6 if c.musical else 2
    sway = math.sin(c.now * speed) * (14 if c.happy else 5) + c.beat * 6
    tx = (150 - 82) * (1 - c.bw)
    tail = (82 + tx, 178, 58 + tx, 150, 48 + sway + tx, 112)
    p.line(*tail, smooth=True, width=17, fill=INK, capstyle="round")
    p.line(*tail, smooth=True, width=12, fill=fur, capstyle="round")

    p.tag = "body"
    p.oval(70, 98, 230, 222, fill=fur, outline=INK, width=2)
    p.oval(115, 120, 185, 205, fill=lk["belly"], outline="")
    if lk["spots"]:
        for x, y, r in ((88, 140, 9), (205, 132, 7), (195, 160, 10), (100, 168, 6)):
            p.oval(x - r, y - r, x + r, y + r, fill=lk["spot"], outline="")
    p.draw_collar(c, (102, 116, 150, 142, 198, 116), (150, 143))


def draw_head(p, c):
    lk, now = c.lk, c.now
    fur, belly, ear = lk["fur"], lk["belly"], lk["ear"]
    up = lk["ears"] == "up"
    if up:
        for sx in (1, -1):
            p.poly(mirror(92, sx), 62, mirror(98, sx), 2, mirror(142, sx), 34, fill=ear, outline=INK, width=2)
            p.poly(mirror(101, sx), 52, mirror(104, sx), 18, mirror(132, sx), 38, fill=PINK, outline="")
    p.oval(*HEAD, fill=fur, outline=INK, width=2)
    if lk["blaze"]:
        p.poly(140, 30, 160, 30, 168, 70, 132, 70, fill=belly, outline="")
        p.oval(132, 50, 168, 90, fill=belly, outline="")
    if lk["spots"]:
        p.oval(162, 36, 186, 58, fill=lk["spot"], outline="")
        p.oval(104, 92, 116, 104, fill=lk["spot"], outline="")
    if not up:
        flap = math.sin(now * 14) * 3 if (c.petting or c.typing) else c.beat * 4
        for sx in (1, -1):
            m = lambda x: mirror(x, sx)
            p.poly(m(108), 32, m(80), 36, m(64 - flap), 70, m(68 - flap), 104, m(84), 112, m(98), 96, m(104), 60,
                   smooth=True, fill=ear, outline=INK, width=2)
    p.oval(118, 80, 182, 122, fill=belly, outline=INK, width=1)

    p.draw_eyes(c, (121, 179), 69, 10, 11)
    for ex in (121, 179):  # lông mày chấm
        p.oval(ex - 6, 46, ex + 2, 51, fill=c.dark, outline="")
    p.draw_blush(c, (106, 194), 88)
    p.draw_glasses(c, (121, 179), 69)

    p.oval(138, 82, 162, 98, fill=lk["nose"], outline="")
    p.oval(142, 84, 150, 89, fill=mix(lk["nose"], "#ffffff", 0.35), outline="")
    p.line(150, 98, 150, 106, fill=INK, width=2)
    p.line(150, 106, 141, 112, 132, 106, smooth=True, fill=INK, width=2)
    p.line(150, 106, 159, 112, 168, 106, smooth=True, fill=INK, width=2)
    tongue = c.petting or c.mood == "music" or (c.typing and int(now * 2) % 2 == 0)
    if tongue and c.mood != "call":
        p.oval(142, 107, 158, 128, fill=lk["tongue"], outline=INK, width=1)
        p.line(150, 110, 150, 122, fill=mix(lk["tongue"], "#000000", 0.2), width=1)

    p.draw_sweat(c, 205, 38)
    p.draw_hat(c, cx=150, top=6, band_y=44, hw=58, bow=(186, 34))
    p.draw_headphones(c)


def draw_front(p, c):
    lk = c.lk
    p.draw_paws(c, lk["fur"], lk["belly"] if lk["white_paws"] else lk["fur"], style="pads", pad=PAD)
