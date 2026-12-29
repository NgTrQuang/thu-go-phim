"""Ngựa: mặt dài, bờm + đuôi bay theo nhạc / khi gõ nhanh, móng guốc "cộp"."""
import math
import random

from .base import INK, PINK, mirror, mix, pick

NAME = "Ngựa"
DEFAULT_NAME = "Ngựa Con"
DEFAULT_PRESET = "Nâu hạt dẻ"
PRESETS = {
    "Nâu hạt dẻ": dict(fur="#9c5b2e", muzzle="#c98d62", mane="#3b2416", hoof="#4a3b35", eye="#2b1a10",
                       blaze=True, socks=False, spots=False),
    "Ngựa ô":     dict(fur="#2f2a2a", muzzle="#4a4242", mane="#121010", hoof="#3a3a3a", eye="#2b1a10",
                       blaze=False, socks=True, spots=False),
    "Bạch mã":    dict(fur="#f3efe9", muzzle="#e6dcd2", mane="#d9cfc4", hoof="#8a8079", eye="#3b2416",
                       blaze=False, socks=False, spots=False),
    "Vàng kem":   dict(fur="#e7c27d", muzzle="#f3dcb0", mane="#fff4dc", hoof="#6b5a4a", eye="#3b2416",
                       blaze=True, socks=True, spots=False),
    "Xám đốm":    dict(fur="#9aa0a6", muzzle="#c7cbcf", mane="#4f545b", hoof="#3e4247", eye="#2b1a10",
                       blaze=False, socks=False, spots=True),
}
COLOR_FIELDS = [("Lông", "fur"), ("Mõm", "muzzle"), ("Bờm & đuôi", "mane"), ("Móng", "hoof"), ("Mắt", "eye")]
OPTION_FIELDS = [
    ("checks", "Hoa văn:", [("blaze", "Vệt trắng giữa trán"), ("spots", "Đốm lốm đốm")]),
    ("checks", "Chân:", [("socks", "Tất trắng")]),
]
HEAD = (100, 10, 200, 132)
NECK = (150, 130)
LIMBS = True
SHH_POS = (140, 124)
FIX_TEXT, OK_TEXT, PET_TEXT, COMBO_TEXT, BURST_TEXT = "hí... gõ sai rồi", "ổn rồi! ✔", "hí hí~ ♥", "hí hííí!", "cộp!"
TONGUE = "#ff8fa3"


def random_look():
    fur = pick("#9c5b2e", "#2f2a2a", "#f3efe9", "#e7c27d", "#9aa0a6", "#6b4226", "#c08552", "#d9c3a3")
    return dict(
        fur=fur, muzzle=mix(fur, "#ffffff", random.uniform(0.2, 0.45)),
        mane=pick(mix(fur, "#000000", 0.55), "#121010", "#fff4dc", "#3b2416", "#d9cfc4"),
        hoof=pick("#4a3b35", "#3a3a3a", "#6b5a4a"), eye=pick("#2b1a10", "#3b2416", "#5a3a22"),
        blaze=random.random() < 0.4, socks=random.random() < 0.4, spots=random.random() < 0.2)


def _mane_flap(c):
    if c.typing:
        return math.sin(c.now * 14) * 5
    if c.musical:
        return c.beat * 6 + math.sin(c.now * 3) * 2
    return math.sin(c.now * 1.5) * 1.5


def draw_back(p, c):
    lk, now = c.lk, c.now
    flap = _mane_flap(c)
    tx = (150 - 84) * (1 - c.bw)
    for i, dx in enumerate((-6, 0, 6)):  # đuôi: 3 lọn bờm
        sway = math.sin(now * (8 if c.happy else 2) + i) * (10 if c.happy else 4) + flap
        pts = (84 + tx, 172, 58 + tx + dx, 150, 44 + tx + dx + sway, 118 + abs(dx), 52 + tx + dx + sway, 96)
        p.line(*pts, smooth=True, width=12, fill=INK, capstyle="round")
        p.line(*pts, smooth=True, width=8, fill=lk["mane"], capstyle="round")

    p.tag = "body"
    p.oval(70, 98, 230, 222, fill=lk["fur"], outline=INK, width=2)
    p.oval(112, 122, 188, 210, fill=mix(lk["fur"], "#ffffff", 0.15), outline="")
    if lk["spots"]:
        for x, y, r in ((92, 140, 6), (110, 160, 5), (200, 140, 6), (188, 165, 5), (150, 130, 4), (96, 180, 4)):
            p.oval(x - r, y - r, x + r, y + r, fill=mix(lk["fur"], "#ffffff", 0.45), outline="")
    p.draw_collar(c, (104, 126, 150, 148, 196, 126), (150, 149))


def draw_head(p, c):
    lk, now = c.lk, c.now
    fur, mane = lk["fur"], lk["mane"]
    flap = _mane_flap(c)
    # Tai dựng nhỏ
    for sx in (1, -1):
        p.poly(mirror(110, sx), 36, mirror(112, sx), 0, mirror(134, sx), 22, fill=fur, outline=INK, width=2)
        p.poly(mirror(115, sx), 28, mirror(116, sx), 8, mirror(129, sx), 22, fill=PINK, outline="")
    # Bờm phía sau đầu (bên trái) bay theo nhịp
    p.poly(108, 26, 88 + flap, 36, 80 + flap, 66, 90 + flap, 96, 104, 62, smooth=True, fill=mane, outline=INK, width=2)
    p.poly(192, 26, 210 + flap * 0.6, 40, 206 + flap * 0.6, 70, 196, 58, smooth=True, fill=mane, outline=INK, width=2)
    # Đầu trên + mõm
    p.oval(100, 14, 200, 96, fill=fur, outline=INK, width=2)
    if lk["blaze"]:
        p.poly(143, 22, 157, 22, 161, 86, 139, 86, fill="#ffffff", outline="")
    p.oval(108, 66, 192, 132, fill=lk["muzzle"], outline=INK, width=2)
    if lk["blaze"]:
        p.oval(138, 66, 162, 82, fill="#ffffff", outline="")
    # Chỏm bờm trước trán
    fl = flap * 0.5
    p.poly(134, 12, 150, 2, 166, 12, 170 + fl, 34, 158 + fl, 28, 150 + fl, 42, 142 + fl, 28, 130 + fl, 34,
           smooth=True, fill=mane, outline=INK, width=1.5)

    p.draw_eyes(c, (120, 180), 54, 9, 10, lashes=True)
    p.draw_blush(c, (114, 186), 76)
    p.draw_glasses(c, (120, 180), 54, r=14)
    nost = mix(lk["muzzle"], "#000000", 0.45)
    p.oval(130, 104, 140, 114, fill=nost, outline="")
    p.oval(160, 104, 170, 114, fill=nost, outline="")
    p.line(136, 122, 150, 127, 164, 122, smooth=True, fill=INK, width=2)
    if (c.petting or c.mood == "music") and c.mood != "call":
        p.oval(144, 123, 156, 135, fill=TONGUE, outline=INK, width=1)

    p.draw_sweat(c, 200, 30)
    p.draw_hat(c, cx=150, top=2, band_y=26, hw=46, bow=(176, 22))
    p.draw_headphones(c, band=(98, 56, 100, 16, 150, 2, 200, 16, 202, 56), cups=(80, 194), cup_y=(26, 74),
                      mic=(86, 74, 100, 112, 128, 120), mic_end=(126, 120))


def draw_front(p, c):
    lk = c.lk
    p.draw_paws(c, lk["fur"], lk["fur"], style="hoof", hoof=lk["hoof"], socks="#ffffff" if lk["socks"] else None)
