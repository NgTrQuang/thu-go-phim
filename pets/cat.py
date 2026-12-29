"""Mèo: tai nhọn, ria, sọc mướp / tam thể, mắt hai màu, đệm thịt hồng, kêu rừ rừ."""
import math
import random

from .base import BEAN, INK, PINK, mirror, mix, pick

NAME = "Mèo"
DEFAULT_NAME = "Mimi"
DEFAULT_PRESET = "Mướp xám"
PRESETS = {
    "Mướp xám": dict(fur="#8d929a", belly="#e3e5e8", stripe="#5b6068", patch1="#e8913a", patch2="#2e2e34",
                     eye="#9acd32", eye2="#5fa8e8", nose="#e88a9a",
                     stripes=True, calico=False, odd_eyes=False, white_paws=False),
    "Mun":      dict(fur="#2e2e34", belly="#45454d", stripe="#18181b", patch1="#e8913a", patch2="#18181b",
                     eye="#f2c14e", eye2="#5fa8e8", nose="#6b4a52",
                     stripes=False, calico=False, odd_eyes=False, white_paws=False),
    "Vàng":     dict(fur="#f0a04b", belly="#fde7c8", stripe="#c46f22", patch1="#c46f22", patch2="#7a4b2a",
                     eye="#6fbf73", eye2="#5fa8e8", nose="#e88a9a",
                     stripes=True, calico=False, odd_eyes=False, white_paws=False),
    "Tam thể":  dict(fur="#fbf6ee", belly="#ffffff", stripe="#d8d0c4", patch1="#e8913a", patch2="#2e2e34",
                     eye="#d9a441", eye2="#5fa8e8", nose="#e88a9a",
                     stripes=False, calico=True, odd_eyes=False, white_paws=True),
    "Trắng":    dict(fur="#f7f5f2", belly="#ffffff", stripe="#d8d3cc", patch1="#d8d3cc", patch2="#b8b0a6",
                     eye="#5fa8e8", eye2="#f2c14e", nose="#f4a6b5",
                     stripes=False, calico=False, odd_eyes=True, white_paws=True),
}
COLOR_FIELDS = [("Lông", "fur"), ("Bụng / mõm", "belly"), ("Sọc", "stripe"), ("Mảng màu 1", "patch1"),
                ("Mảng màu 2", "patch2"), ("Mắt", "eye"), ("Mắt thứ hai", "eye2"), ("Mũi", "nose")]
OPTION_FIELDS = [
    ("checks", "Hoa văn:", [("stripes", "Sọc mướp"), ("calico", "Mảng màu (tam thể)")]),
    ("checks", "Khác:", [("odd_eyes", "Mắt hai màu"), ("white_paws", "Bàn chân trắng")]),
]
HEAD = (88, 28, 212, 128)
NECK = (150, 126)
LIMBS = True
SHH_POS = (140, 110)
FIX_TEXT, OK_TEXT, PET_TEXT, COMBO_TEXT, BURST_TEXT = "meo... gõ sai rồi", "ổn rồi meo~", "rừ rừ~ ♥", "meo meo!", "bụp!"


def scratch_pos(now):
    """Mèo không gãi đầu mà liếm chân."""
    return (163 + math.sin(now * 18) * 3, 110), False


def random_look():
    fur = pick("#8d929a", "#2e2e34", "#f0a04b", "#fbf6ee", "#f7f5f2", "#a9744f", "#c9b79c", "#6b6f78")
    calico = random.random() < 0.25
    return dict(
        fur=fur, belly=mix(fur, "#ffffff", random.uniform(0.5, 0.85)), stripe=mix(fur, "#000000", 0.35),
        patch1=pick("#e8913a", "#c46f22", "#d9a441"), patch2=pick("#2e2e34", "#5a4032"),
        eye=pick("#9acd32", "#f2c14e", "#6fbf73", "#5fa8e8", "#d9a441"), eye2=pick("#5fa8e8", "#f2c14e"),
        nose=pick("#e88a9a", "#f4a6b5", "#6b4a52"),
        stripes=(not calico) and random.random() < 0.5, calico=calico,
        odd_eyes=random.random() < 0.15, white_paws=random.random() < 0.4)


def draw_back(p, c):
    lk, now = c.lk, c.now
    fur = lk["fur"]
    speed = 7 if c.petting else 5 if c.typing else 4 if c.musical else 1.4
    sway = math.sin(now * speed) * (10 if c.happy else 5) + c.beat * 5
    tx = (150 - 80) * (1 - c.bw)
    tail = (80 + tx, 185, 45 + tx, 165, 30 + sway + tx, 120, 50 + sway + tx, 95)
    p.line(*tail, smooth=True, width=18, fill=INK, capstyle="round")
    p.line(*tail, smooth=True, width=13, fill=fur, capstyle="round")
    if lk["stripes"]:
        p.oval(44 + sway + tx, 89, 58 + sway + tx, 103, fill=lk["stripe"], outline="")  # chóp đuôi đậm

    p.tag = "body"
    p.oval(70, 95, 230, 220, fill=fur, outline=INK, width=2)
    p.oval(115, 118, 185, 205, fill=lk["belly"], outline="")
    if lk["calico"]:
        p.oval(80, 130, 120, 175, fill=lk["patch1"], outline="")
        p.oval(180, 115, 220, 160, fill=lk["patch2"], outline="")
    if lk["stripes"]:
        for y in (120, 140, 160):
            p.line(76, y, 92, y + 4, fill=lk["stripe"], width=3, capstyle="round")
            p.line(224, y, 208, y + 4, fill=lk["stripe"], width=3, capstyle="round")
    p.draw_collar(c, (102, 114, 150, 140, 198, 114), (150, 141))


def draw_head(p, c):
    lk, now = c.lk, c.now
    fur = lk["fur"]
    for sx in (1, -1):
        p.poly(mirror(95, sx), 62, mirror(100, sx), 8, mirror(137, sx), 36, fill=fur, outline=INK, width=2)
        p.poly(mirror(104, sx), 52, mirror(106, sx), 22, mirror(128, sx), 39, fill=PINK, outline="")
    p.oval(*HEAD, fill=fur, outline=INK, width=2)
    if lk["calico"]:
        p.oval(100, 40, 140, 76, fill=lk["patch1"], outline="")
        p.oval(163, 38, 198, 70, fill=lk["patch2"], outline="")
    if lk["stripes"]:
        for x0, x1 in ((140, 143), (150, 150), (160, 157)):
            p.line(x0, 34, x1, 52, fill=lk["stripe"], width=3, capstyle="round")
        for sx in (1, -1):
            p.line(mirror(90, sx), 84, mirror(104, sx), 87, fill=lk["stripe"], width=3, capstyle="round")
            p.line(mirror(91, sx), 95, mirror(105, sx), 95, fill=lk["stripe"], width=3, capstyle="round")
    p.oval(127, 88, 173, 115, fill=lk["belly"], outline="")

    colors = (lk["eye"], lk["eye2"]) if lk["odd_eyes"] else (lk["eye"], lk["eye"])
    p.draw_eyes(c, (125, 175), 78, 11, 13, pupil="slit", colors=colors)
    p.draw_blush(c, (110, 190), 96)
    p.draw_glasses(c, (125, 175), 78)

    p.poly(144, 93, 156, 93, 150, 100, fill=lk["nose"], outline=INK, width=1)
    p.line(150, 100, 150, 104, fill=INK, width=2)
    p.line(150, 104, 145, 108, 139, 105, smooth=True, fill=INK, width=2)
    p.line(150, 104, 155, 108, 161, 105, smooth=True, fill=INK, width=2)
    for sx in (1, -1):
        p.line(mirror(120, sx), 99, mirror(86, sx), 94, fill=INK, width=1)
        p.line(mirror(120, sx), 103, mirror(85, sx), 105, fill=INK, width=1)
    if (c.petting or c.scratching) and c.mood != "call":
        p.oval(145, 105, 155, 115, fill="#ff8fa3", outline=INK, width=1)

    p.draw_sweat(c, 205, 40)
    p.draw_hat(c, cx=150, top=12, band_y=40, hw=54, bow=(182, 40))
    p.draw_headphones(c)


def draw_front(p, c):
    lk = c.lk
    p.draw_paws(c, lk["fur"], lk["belly"] if lk["white_paws"] else lk["fur"], style="beans", pad=BEAN)
