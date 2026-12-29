"""Đóng gói Thú Gõ Phím thành một file ThuGoPhim.exe (Windows) bằng PyInstaller.

Chạy:  python tools/build.py      (hoặc bấm đúp build.bat)
Kết quả: dist/ThuGoPhim.exe. Cần PyInstaller (pip install pyinstaller) — chỉ cần lúc đóng gói,
người dùng file .exe không cần cài Python hay thứ gì khác.
"""
import hashlib
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import icon  # noqa: E402

BUILD = os.path.join(ROOT, "build")
DIST = os.path.join(ROOT, "dist")
NAME = "ThuGoPhim"
ICO_SIZES = (16, 20, 24, 32, 40, 48, 64, 256)


def _dib(rows):
    """Một ảnh trong file .ico: BITMAPINFOHEADER + điểm ảnh BGRA (từ dưới lên) + mặt nạ AND."""
    size = len(rows)
    head = (40).to_bytes(4, "little") + size.to_bytes(4, "little") + (size * 2).to_bytes(4, "little")
    head += (1).to_bytes(2, "little") + (32).to_bytes(2, "little") + bytes(24)
    px = bytearray()
    for row in reversed(rows):
        for r, g, b, a in row:
            px += bytes((b, g, r, a))
    mask = bytes(((size + 31) // 32) * 4 * size)
    return head + bytes(px) + mask


def write_ico(path):
    images = [_dib(icon.pixels(s)) for s in ICO_SIZES]
    out = bytearray((0).to_bytes(2, "little") + (1).to_bytes(2, "little") + len(images).to_bytes(2, "little"))
    offset = 6 + 16 * len(images)
    for s, data in zip(ICO_SIZES, images):
        dim = 0 if s >= 256 else s
        out += bytes((dim, dim, 0, 0)) + (1).to_bytes(2, "little") + (32).to_bytes(2, "little")
        out += len(data).to_bytes(4, "little") + offset.to_bytes(4, "little")
        offset += len(data)
    for data in images:
        out += data
    with open(path, "wb") as f:
        f.write(out)


def main():
    os.makedirs(BUILD, exist_ok=True)
    ico = os.path.join(BUILD, "icon.ico")
    print("Tạo biểu tượng:", ico)
    write_ico(ico)
    cmd = [sys.executable, "-m", "PyInstaller", "--noconfirm", "--clean", "--onefile", "--windowed",
           "--name", NAME, "--icon", ico,
           "--distpath", DIST, "--workpath", os.path.join(BUILD, "pyinstaller"), "--specpath", BUILD,
           # Không cần các gói nặng này (chỉ dùng thư viện chuẩn): loại ra cho file nhỏ hơn
           "--exclude-module", "PIL", "--exclude-module", "numpy", "--exclude-module", "pyflakes",
           "--exclude-module", "unittest", "--exclude-module", "pydoc",
           os.path.join(ROOT, "cho_go_phim.py")]
    print("Chạy PyInstaller…")
    subprocess.run(cmd, check=True, cwd=ROOT)
    exe = os.path.join(DIST, NAME + ".exe")
    data = open(exe, "rb").read()
    print(f"\nXong: {exe}")
    print(f"Kích thước: {len(data) / 1024 / 1024:.1f} MB")
    print(f"SHA-256: {hashlib.sha256(data).hexdigest()}")


if __name__ == "__main__":
    main()
