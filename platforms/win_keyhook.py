"""Nghe phím toàn hệ thống trên Windows bằng low-level keyboard hook (WH_KEYBOARD_LL).

Chỉ lấy MÃ PHÍM (virtual-key code) để linh vật biết phải đập phím nào.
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


user32.GetKeyNameTextW.restype = ctypes.c_int


def key_name_fallback(scan, flags):
    """Tên phím theo bố cục bàn phím của Windows (cho các phím không có trong keymap.py)."""
    buf = ctypes.create_unicode_buffer(32)
    if user32.GetKeyNameTextW((scan << 16) | ((flags & 1) << 24), buf, 32):
        return buf.value[:6]
    return None
