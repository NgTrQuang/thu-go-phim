"""Hằng số & tiện ích dùng chung cho mọi linh vật."""
import random

INK = "#2a2324"     # màu nét viền
PINK = "#f4a6b5"    # má hồng, trong tai
PAD = "#6b4f45"     # đệm chân (chó)
BEAN = "#ff9fb2"    # đệm thịt (mèo)
HP_BAND = "#3f3d56"  # quai tai nghe


def mix(color, other, t):
    """Trộn hai màu hex: t=0 -> color, t=1 -> other."""
    a = [int(color[i:i + 2], 16) for i in (1, 3, 5)]
    b = [int(other[i:i + 2], 16) for i in (1, 3, 5)]
    return "#" + "".join(f"{round(x + (y - x) * t):02x}" for x, y in zip(a, b))


def is_light(color):
    return sum(int(color[i:i + 2], 16) for i in (1, 3, 5)) > 450


def pick(*options):
    return random.choice(options)


def mirror(x, sx):
    """Lật toạ độ x qua trục giữa con vật (x = 150)."""
    return 150 + (x - 150) * sx
