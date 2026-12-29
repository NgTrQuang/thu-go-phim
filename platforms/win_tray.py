"""Biểu tượng ở khay hệ thống Windows (cạnh đồng hồ), bằng Shell_NotifyIconW qua ctypes.

Chạy trên một luồng riêng có cửa sổ ẩn để nhận sự kiện chuột từ biểu tượng.
- Bấm trái: đưa ('left',) vào hàng đợi.
- Bấm phải: hiện menu gốc của Windows (đóng đúng cách khi bấm ra ngoài); mục được chọn
  đưa vào hàng đợi dạng ('cmd', mã). Danh sách mục do giao diện đặt qua thuộc tính menu.
Giao diện Tk tự đọc hàng đợi ở mỗi khung hình.
Tự thêm lại biểu tượng nếu Explorer khởi động lại. Không dùng mạng, không ghi file.
"""
import ctypes
import ctypes.wintypes as wt
import queue
import threading

user32 = ctypes.WinDLL("user32", use_last_error=True)
shell32 = ctypes.WinDLL("shell32", use_last_error=True)
kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)

LRESULT = ctypes.c_ssize_t
WNDPROC = ctypes.WINFUNCTYPE(LRESULT, wt.HWND, wt.UINT, wt.WPARAM, wt.LPARAM)

WM_NULL, WM_DESTROY, WM_CLOSE, WM_APP = 0x0000, 0x0002, 0x0010, 0x8000
WM_LBUTTONUP, WM_RBUTTONUP = 0x0202, 0x0205
WM_TRAY = WM_APP + 1
WM_SHOW = WM_APP + 2     # bản thứ hai vừa được mở: nhờ bản đang chạy hiện linh vật lên
CLASS_NAME = "ThuGoPhimTray"
NIM_ADD, NIM_MODIFY, NIM_DELETE = 0, 1, 2
NIF_MESSAGE, NIF_ICON, NIF_TIP = 1, 2, 4
MF_STRING, MF_GRAYED, MF_CHECKED, MF_SEPARATOR = 0x0, 0x1, 0x8, 0x800
TPM_RIGHTBUTTON, TPM_NONOTIFY, TPM_RETURNCMD, TPM_BOTTOMALIGN = 0x2, 0x80, 0x100, 0x20


class GUID(ctypes.Structure):
    _fields_ = [("a", wt.DWORD), ("b", wt.WORD), ("c", wt.WORD), ("d", ctypes.c_ubyte * 8)]


class NOTIFYICONDATAW(ctypes.Structure):
    _fields_ = [
        ("cbSize", wt.DWORD), ("hWnd", wt.HWND), ("uID", wt.UINT), ("uFlags", wt.UINT),
        ("uCallbackMessage", wt.UINT), ("hIcon", wt.HICON), ("szTip", wt.WCHAR * 128),
        ("dwState", wt.DWORD), ("dwStateMask", wt.DWORD), ("szInfo", wt.WCHAR * 256),
        ("uVersion", wt.UINT), ("szInfoTitle", wt.WCHAR * 64), ("dwInfoFlags", wt.DWORD),
        ("guidItem", GUID), ("hBalloonIcon", wt.HICON),
    ]


class WNDCLASSW(ctypes.Structure):
    _fields_ = [
        ("style", wt.UINT), ("lpfnWndProc", WNDPROC), ("cbClsExtra", ctypes.c_int),
        ("cbWndExtra", ctypes.c_int), ("hInstance", wt.HINSTANCE), ("hIcon", wt.HICON),
        ("hCursor", wt.HANDLE), ("hbrBackground", wt.HBRUSH), ("lpszMenuName", wt.LPCWSTR),
        ("lpszClassName", wt.LPCWSTR),
    ]


user32.DefWindowProcW.argtypes = [wt.HWND, wt.UINT, wt.WPARAM, wt.LPARAM]
user32.DefWindowProcW.restype = LRESULT
user32.RegisterClassW.argtypes = [ctypes.POINTER(WNDCLASSW)]
user32.RegisterClassW.restype = wt.ATOM
user32.CreateWindowExW.argtypes = [wt.DWORD, wt.LPCWSTR, wt.LPCWSTR, wt.DWORD, ctypes.c_int, ctypes.c_int,
                                   ctypes.c_int, ctypes.c_int, wt.HWND, wt.HMENU, wt.HINSTANCE, wt.LPVOID]
user32.CreateWindowExW.restype = wt.HWND
user32.DestroyWindow.argtypes = [wt.HWND]
user32.PostMessageW.argtypes = [wt.HWND, wt.UINT, wt.WPARAM, wt.LPARAM]
user32.GetMessageW.argtypes = [ctypes.POINTER(wt.MSG), wt.HWND, wt.UINT, wt.UINT]
user32.TranslateMessage.argtypes = [ctypes.POINTER(wt.MSG)]
user32.DispatchMessageW.argtypes = [ctypes.POINTER(wt.MSG)]
user32.DispatchMessageW.restype = LRESULT
user32.RegisterWindowMessageW.argtypes = [wt.LPCWSTR]
user32.RegisterWindowMessageW.restype = wt.UINT
user32.CreateIconFromResourceEx.argtypes = [ctypes.c_void_p, wt.DWORD, wt.BOOL, wt.DWORD,
                                            ctypes.c_int, ctypes.c_int, wt.UINT]
user32.CreateIconFromResourceEx.restype = wt.HICON
user32.DestroyIcon.argtypes = [wt.HICON]
user32.GetCursorPos.argtypes = [ctypes.POINTER(wt.POINT)]
user32.SetForegroundWindow.argtypes = [wt.HWND]
user32.PostQuitMessage.argtypes = [ctypes.c_int]
user32.CreatePopupMenu.restype = wt.HMENU
user32.AppendMenuW.argtypes = [wt.HMENU, wt.UINT, ctypes.c_size_t, wt.LPCWSTR]
user32.TrackPopupMenu.argtypes = [wt.HMENU, wt.UINT, ctypes.c_int, ctypes.c_int, ctypes.c_int, wt.HWND, wt.LPVOID]
user32.TrackPopupMenu.restype = ctypes.c_int
user32.DestroyMenu.argtypes = [wt.HMENU]
user32.SetMenuDefaultItem.argtypes = [wt.HMENU, wt.UINT, wt.UINT]
shell32.Shell_NotifyIconW.argtypes = [wt.DWORD, ctypes.POINTER(NOTIFYICONDATAW)]
shell32.Shell_NotifyIconW.restype = wt.BOOL
kernel32.GetModuleHandleW.argtypes = [wt.LPCWSTR]
kernel32.GetModuleHandleW.restype = wt.HMODULE


def notify_running():
    """Nhờ bản đang chạy hiện linh vật lên (gọi từ bản thứ hai trước khi thoát)."""
    user32.FindWindowW.argtypes = [wt.LPCWSTR, wt.LPCWSTR]
    user32.FindWindowW.restype = wt.HWND
    hwnd = user32.FindWindowW(CLASS_NAME, None)
    if hwnd:
        user32.PostMessageW(hwnd, WM_SHOW, 0, 0)
    return bool(hwnd)


def make_icon(rows):
    """Tạo HICON từ điểm ảnh RGBA (danh sách hàng, hàng trên cùng trước)."""
    size = len(rows)
    header = (40).to_bytes(4, "little") + size.to_bytes(4, "little") + (size * 2).to_bytes(4, "little")
    header += (1).to_bytes(2, "little") + (32).to_bytes(2, "little") + bytes(24)
    xor = bytearray()
    for row in reversed(rows):                      # DIB lưu từ dưới lên
        for r, g, b, a in row:
            xor += bytes((b, g, r, a))
    mask_row = ((size + 31) // 32) * 4
    data = bytes(header) + bytes(xor) + bytes(mask_row * size)
    buf = ctypes.create_string_buffer(data, len(data))
    return user32.CreateIconFromResourceEx(buf, len(data), True, 0x00030000, size, size, 0)


class Tray:
    """Biểu tượng khay. events: hàng đợi ('left',) hoặc ('cmd', mã).

    menu: danh sách mục, mỗi mục (mã, nhãn, đánh dấu, dùng được, mặc định) hoặc None = đường kẻ.
    """

    _class_registered = False

    def __init__(self, icon_rows, tip):
        self.events = queue.SimpleQueue()
        self._tip = tip[:127]
        self._rows = icon_rows
        self._hwnd = None
        self._hicon = None
        self._ready = threading.Event()
        self._proc = WNDPROC(self._wndproc)        # giữ tham chiếu để không bị thu hồi
        self._taskbar_created = user32.RegisterWindowMessageW("TaskbarCreated")
        self.ok = False
        self.menu = []

    def start(self):
        threading.Thread(target=self._run, name="tray", daemon=True).start()
        self._ready.wait(3)
        return self.ok

    def stop(self):
        if self._hwnd:
            user32.PostMessageW(self._hwnd, WM_CLOSE, 0, 0)

    def set_tip(self, tip):
        tip = tip[:127]
        if tip == self._tip or not self._hwnd:
            return
        self._tip = tip
        nid = self._nid(NIF_TIP)
        shell32.Shell_NotifyIconW(NIM_MODIFY, ctypes.byref(nid))

    # ---------- luồng khay ----------
    def _nid(self, flags):
        nid = NOTIFYICONDATAW()
        nid.cbSize = ctypes.sizeof(NOTIFYICONDATAW)
        nid.hWnd, nid.uID, nid.uFlags = self._hwnd, 1, flags
        nid.uCallbackMessage, nid.hIcon, nid.szTip = WM_TRAY, self._hicon, self._tip
        return nid

    def _add(self):
        nid = self._nid(NIF_MESSAGE | NIF_ICON | NIF_TIP)
        return bool(shell32.Shell_NotifyIconW(NIM_ADD, ctypes.byref(nid)))

    def _run(self):
        hinst = kernel32.GetModuleHandleW(None)
        cls_name = CLASS_NAME
        if not Tray._class_registered:
            wc = WNDCLASSW()
            wc.lpfnWndProc, wc.hInstance, wc.lpszClassName = self._proc, hinst, cls_name
            Tray._class_registered = bool(user32.RegisterClassW(ctypes.byref(wc)))
            Tray._wc_proc = self._proc
        if Tray._class_registered:
            Tray._active = self
            self._hwnd = user32.CreateWindowExW(0, cls_name, "Thú Gõ Phím", 0, 0, 0, 0, 0,
                                                None, None, hinst, None)
        if self._hwnd:
            self._hicon = make_icon(self._rows)
            self.ok = self._add()
        self._ready.set()
        if not self.ok:
            if self._hwnd:
                user32.DestroyWindow(self._hwnd)
            self._hwnd = None
            return
        msg = wt.MSG()
        while user32.GetMessageW(ctypes.byref(msg), None, 0, 0) > 0:
            user32.TranslateMessage(ctypes.byref(msg))
            user32.DispatchMessageW(ctypes.byref(msg))
        if self._hicon:
            user32.DestroyIcon(self._hicon)

    def _popup(self):
        """Menu gốc của Windows tại con trỏ. Trả về mã mục được chọn (0 nếu bấm ra ngoài)."""
        items = list(self.menu)
        if not items:
            return 0
        hmenu = user32.CreatePopupMenu()
        for it in items:
            if it is None:
                user32.AppendMenuW(hmenu, MF_SEPARATOR, 0, None)
                continue
            cmd, label, checked, enabled, default = it
            flags = MF_STRING | (MF_CHECKED if checked else 0) | (0 if enabled else MF_GRAYED)
            user32.AppendMenuW(hmenu, flags, cmd, label)
            if default:                                   # in đậm mục chính (= bấm trái)
                user32.SetMenuDefaultItem(hmenu, cmd, False)
        pt = wt.POINT()
        user32.GetCursorPos(ctypes.byref(pt))
        # Theo hướng dẫn của Microsoft: phải đưa cửa sổ của mình lên trước, nếu không menu
        # sẽ không tự đóng khi bấm ra ngoài; gửi WM_NULL sau đó để menu đóng hẳn.
        user32.SetForegroundWindow(self._hwnd)
        cmd = user32.TrackPopupMenu(hmenu, TPM_RIGHTBUTTON | TPM_RETURNCMD | TPM_NONOTIFY | TPM_BOTTOMALIGN,
                                    pt.x, pt.y, 0, self._hwnd, None)
        user32.PostMessageW(self._hwnd, WM_NULL, 0, 0)
        user32.DestroyMenu(hmenu)
        return cmd

    @staticmethod
    def _wndproc(hwnd, msg, wparam, lparam):
        self = getattr(Tray, "_active", None)
        if self is not None and hwnd == self._hwnd:
            if msg == WM_TRAY:
                event = lparam & 0xFFFF
                if event == WM_LBUTTONUP:
                    self.events.put(("left",))
                elif event == WM_RBUTTONUP:
                    cmd = self._popup()
                    if cmd:
                        self.events.put(("cmd", cmd))
                return 0
            if msg == WM_SHOW:
                self.events.put(("show",))
                return 0
            if msg == self._taskbar_created:          # Explorer khởi động lại: thêm lại biểu tượng
                self._add()
                return 0
            if msg == WM_CLOSE:
                nid = self._nid(0)
                shell32.Shell_NotifyIconW(NIM_DELETE, ctypes.byref(nid))
                user32.DestroyWindow(hwnd)
                self._hwnd = None
                return 0
            if msg == WM_DESTROY:
                user32.PostQuitMessage(0)
                return 0
        return user32.DefWindowProcW(hwnd, msg, wparam, lparam)
