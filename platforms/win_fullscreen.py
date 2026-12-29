"""Biết có ứng dụng nào đang chạy toàn màn hình (xem phim, trình chiếu, chơi game) hay không.

Chỉ hỏi Windows hai điều, không chụp và không đọc nội dung màn hình:
  1. SHQueryUserNotificationState: Windows tự báo "đang có app toàn màn hình / game / trình chiếu".
  2. Dự phòng: cửa sổ đang dùng có phủ kín đúng màn hình đang chứa linh vật không
     (bắt được video toàn màn hình trong trình duyệt, game cửa sổ không viền).
Bỏ qua desktop, thanh tác vụ, màn hình Alt+Tab / Task View và cửa sổ của chính app.
"""
import ctypes
import ctypes.wintypes as wt
import os

user32 = ctypes.WinDLL("user32", use_last_error=True)
shell32 = ctypes.WinDLL("shell32", use_last_error=True)

QUNS_BUSY, QUNS_RUNNING_D3D_FULL_SCREEN, QUNS_PRESENTATION_MODE = 2, 3, 4
MONITOR_DEFAULTTONEAREST = 2
IGNORED_CLASSES = {
    "Progman", "WorkerW", "Shell_TrayWnd", "Shell_SecondaryTrayWnd",           # desktop, thanh tác vụ
    "XamlExplorerHostIslandWindow", "MultitaskingViewFrame", "ForegroundStaging",  # Alt+Tab, Task View
    "Windows.UI.Core.CoreWindow", "LockScreenControllerProxyWindow",            # Start, tìm kiếm, khoá màn hình
}


class MONITORINFO(ctypes.Structure):
    _fields_ = [("cbSize", wt.DWORD), ("rcMonitor", wt.RECT), ("rcWork", wt.RECT), ("dwFlags", wt.DWORD)]


user32.GetForegroundWindow.restype = wt.HWND
user32.GetWindowRect.argtypes = [wt.HWND, ctypes.POINTER(wt.RECT)]
user32.GetClassNameW.argtypes = [wt.HWND, wt.LPWSTR, ctypes.c_int]
user32.GetWindowThreadProcessId.argtypes = [wt.HWND, ctypes.POINTER(wt.DWORD)]
user32.IsWindowVisible.argtypes = [wt.HWND]
user32.MonitorFromWindow.argtypes = [wt.HWND, wt.DWORD]
user32.MonitorFromWindow.restype = wt.HMONITOR
user32.MonitorFromPoint.argtypes = [wt.POINT, wt.DWORD]
user32.MonitorFromPoint.restype = wt.HMONITOR
user32.GetMonitorInfoW.argtypes = [wt.HMONITOR, ctypes.POINTER(MONITORINFO)]
shell32.SHQueryUserNotificationState.argtypes = [ctypes.POINTER(ctypes.c_int)]

_MY_PID = os.getpid()


def _class_name(hwnd):
    buf = ctypes.create_unicode_buffer(128)
    user32.GetClassNameW(hwnd, buf, 128)
    return buf.value


def _system_says_fullscreen():
    state = ctypes.c_int(0)
    try:
        if shell32.SHQueryUserNotificationState(ctypes.byref(state)) != 0:
            return False
    except (AttributeError, OSError):
        return False
    return state.value in (QUNS_BUSY, QUNS_RUNNING_D3D_FULL_SCREEN, QUNS_PRESENTATION_MODE)


def fullscreen_on(x, y):
    """True nếu có app toàn màn hình trên màn hình chứa điểm (x, y) (toạ độ thật của màn hình)."""
    hwnd = user32.GetForegroundWindow()
    if not hwnd or not user32.IsWindowVisible(hwnd):
        return False
    pid = wt.DWORD()
    user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
    if pid.value == _MY_PID or _class_name(hwnd) in IGNORED_CLASSES:
        return False
    mon = user32.MonitorFromWindow(hwnd, MONITOR_DEFAULTTONEAREST)
    if mon != user32.MonitorFromPoint(wt.POINT(int(x), int(y)), MONITOR_DEFAULTTONEAREST):
        return False                    # app toàn màn hình ở màn hình khác: không cần ẩn
    info = MONITORINFO()
    info.cbSize = ctypes.sizeof(MONITORINFO)
    if not user32.GetMonitorInfoW(mon, ctypes.byref(info)):
        return False
    r, m = wt.RECT(), info.rcMonitor
    user32.GetWindowRect(hwnd, ctypes.byref(r))
    covers = r.left <= m.left and r.top <= m.top and r.right >= m.right and r.bottom >= m.bottom
    return covers or _system_says_fullscreen()
