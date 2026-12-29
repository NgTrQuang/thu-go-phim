"""Nghe phím toàn hệ thống trên Windows bằng low-level keyboard hook (WH_KEYBOARD_LL).

Chỉ lấy MÃ PHÍM (virtual-key code) để con mèo biết phải đập phím nào.
Không ghi file, không lưu lịch sử, không dùng mạng: sự kiện chỉ được đưa vào
một hàng đợi trong bộ nhớ, giao diện đọc xong là bỏ.
"""
import ctypes
import ctypes.wintypes as wt
import queue
import threading

user32 = ctypes.WinDLL("user32", use_last_error=True)
kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)

WH_KEYBOARD_LL = 13
WM_KEYDOWN, WM_KEYUP, WM_SYSKEYDOWN, WM_SYSKEYUP = 0x0100, 0x0101, 0x0104, 0x0105
WM_QUIT = 0x0012
LRESULT = ctypes.c_ssize_t


class KBDLLHOOKSTRUCT(ctypes.Structure):
    _fields_ = [
        ("vkCode", wt.DWORD),
        ("scanCode", wt.DWORD),
        ("flags", wt.DWORD),
        ("time", wt.DWORD),
        ("dwExtraInfo", ctypes.c_size_t),
    ]


HOOKPROC = ctypes.WINFUNCTYPE(LRESULT, ctypes.c_int, wt.WPARAM, wt.LPARAM)

user32.SetWindowsHookExW.argtypes = [ctypes.c_int, HOOKPROC, wt.HINSTANCE, wt.DWORD]
user32.SetWindowsHookExW.restype = wt.HHOOK
user32.CallNextHookEx.argtypes = [wt.HHOOK, ctypes.c_int, wt.WPARAM, wt.LPARAM]
user32.CallNextHookEx.restype = LRESULT
user32.UnhookWindowsHookEx.argtypes = [wt.HHOOK]
user32.GetMessageW.argtypes = [ctypes.POINTER(wt.MSG), wt.HWND, wt.UINT, wt.UINT]
user32.PostThreadMessageW.argtypes = [wt.DWORD, wt.UINT, wt.WPARAM, wt.LPARAM]
user32.GetKeyNameTextW.argtypes = [wt.LONG, wt.LPWSTR, ctypes.c_int]
kernel32.GetModuleHandleW.argtypes = [wt.LPCWSTR]
kernel32.GetModuleHandleW.restype = wt.HMODULE


class KeyHook:
    """Chạy hook trên một luồng riêng (hook cần vòng lặp message của chính luồng đó)."""

    def __init__(self):
        self.events = queue.SimpleQueue()  # ('down'|'up', vk, scan, flags)
        self._tid = None
        self._down = set()
        self._proc = HOOKPROC(self._callback)  # giữ tham chiếu để không bị thu hồi

    def start(self):
        threading.Thread(target=self._run, name="keyhook", daemon=True).start()

    def stop(self):
        if self._tid:
            user32.PostThreadMessageW(self._tid, WM_QUIT, 0, 0)
            self._tid = None

    def _run(self):
        self._tid = kernel32.GetCurrentThreadId()
        hook = user32.SetWindowsHookExW(WH_KEYBOARD_LL, self._proc, kernel32.GetModuleHandleW(None), 0)
        if not hook:
            self.events.put(("error", ctypes.get_last_error(), 0, 0))
            return
        msg = wt.MSG()
        while user32.GetMessageW(ctypes.byref(msg), None, 0, 0) > 0:
            pass
        user32.UnhookWindowsHookEx(hook)

    def _callback(self, code, wparam, lparam):
        # Phải trả về thật nhanh để không làm chậm bàn phím của hệ thống.
        if code == 0:
            k = ctypes.cast(lparam, ctypes.POINTER(KBDLLHOOKSTRUCT)).contents
            if wparam in (WM_KEYDOWN, WM_SYSKEYDOWN):
                if k.vkCode not in self._down:  # bỏ qua lặp phím khi giữ
                    self._down.add(k.vkCode)
                    self.events.put(("down", k.vkCode, k.scanCode, k.flags))
            elif wparam in (WM_KEYUP, WM_SYSKEYUP):
                self._down.discard(k.vkCode)
                self.events.put(("up", k.vkCode, k.scanCode, k.flags))
        return user32.CallNextHookEx(None, code, wparam, lparam)


_NAMES = {
    0x08: "⌫", 0x09: "Tab", 0x0D: "Enter", 0x10: "Shift", 0xA0: "Shift", 0xA1: "Shift",
    0x11: "Ctrl", 0xA2: "Ctrl", 0xA3: "Ctrl", 0x12: "Alt", 0xA4: "Alt", 0xA5: "Alt",
    0x14: "Caps", 0x1B: "Esc", 0x20: "Space", 0x21: "PgUp", 0x22: "PgDn", 0x23: "End",
    0x24: "Home", 0x25: "←", 0x26: "↑", 0x27: "→", 0x28: "↓", 0x2D: "Ins", 0x2E: "Del",
    0x5B: "Win", 0x5C: "Win",
}


def key_name(vk, scan, flags):
    if vk in _NAMES:
        return _NAMES[vk]
    if 0x30 <= vk <= 0x39 or 0x41 <= vk <= 0x5A:
        return chr(vk)
    if 0x70 <= vk <= 0x87:
        return f"F{vk - 0x6F}"
    if 0x60 <= vk <= 0x69:
        return str(vk - 0x60)
    buf = ctypes.create_unicode_buffer(32)
    if user32.GetKeyNameTextW((scan << 16) | ((flags & 1) << 24), buf, 32):
        return buf.value[:6]
    return "•"


# Vị trí gần đúng của phím trên bàn phím: (cột 0..1, hàng 0..4)
_ROWS = [
    [0xC0, 0x31, 0x32, 0x33, 0x34, 0x35, 0x36, 0x37, 0x38, 0x39, 0x30, 0xBD, 0xBB, 0x08],
    [0x09, 0x51, 0x57, 0x45, 0x52, 0x54, 0x59, 0x55, 0x49, 0x4F, 0x50, 0xDB, 0xDD, 0xDC],
    [0x14, 0x41, 0x53, 0x44, 0x46, 0x47, 0x48, 0x4A, 0x4B, 0x4C, 0xBA, 0xDE, 0x0D],
    [0xA0, 0x5A, 0x58, 0x43, 0x56, 0x42, 0x4E, 0x4D, 0xBC, 0xBE, 0xBF, 0xA1],
]
_POS = {}
for _r, _keys in enumerate(_ROWS):
    for _i, _vk in enumerate(_keys):
        _POS[_vk] = ((_i + 0.5) / len(_keys), _r)
_POS.update({
    0x1B: (0.04, 0), 0x20: (0.5, 4), 0xA2: (0.05, 4), 0x11: (0.05, 4), 0x5B: (0.14, 4),
    0xA4: (0.23, 4), 0x12: (0.23, 4), 0xA5: (0.74, 4), 0xA3: (0.85, 4),
    0x25: (0.86, 4), 0x28: (0.92, 4), 0x27: (0.97, 4), 0x26: (0.92, 3),
    0x10: (0.05, 3), 0x2E: (0.97, 0), 0x2D: (0.93, 0), 0x24: (0.93, 1), 0x23: (0.97, 1),
    0x21: (0.93, 2), 0x22: (0.97, 2),
})
for _f in range(12):
    _POS[0x70 + _f] = ((_f + 1.5) / 14, 0)


def key_pos(vk):
    return _POS.get(vk, (0.5, 2))
