"""Biết ứng dụng nào đang phát tiếng (nhạc / video / cuộc gọi) qua Windows Core Audio.

Chỉ đọc hai thứ Windows cung cấp sẵn cho mọi chương trình:
  - danh sách "phiên âm thanh" của thiết bị phát mặc định và tiến trình sở hữu chúng,
  - mức âm lượng tức thời (peak meter) của từng phiên, dùng để nhún theo nhịp.
KHÔNG thu âm, không đọc micro, không lưu và không gửi gì đi đâu.
Muốn thêm ứng dụng của bạn: thêm tên file .exe (chữ thường) vào các danh sách dưới đây.
"""
import ctypes
import ctypes.wintypes as wt
import os
import threading
import time

MUSIC_APPS = {
    "spotify.exe", "zingmp3.exe", "nhaccuatui.exe", "applemusic.exe", "itunes.exe", "music.ui.exe",
    "microsoft.media.player.exe", "foobar2000.exe", "aimp.exe", "musicbee.exe", "winamp.exe",
    "cloudmusic.exe", "qqmusic.exe", "deezer.exe", "tidal.exe", "amazon music.exe",
    "youtube music.exe", "soundcloud.exe", "dopamine.exe",
}
CALL_APPS = {
    "zoom.exe", "teams.exe", "ms-teams.exe", "msteams.exe", "zalo.exe", "discord.exe", "skype.exe",
    "slack.exe", "webex.exe", "ciscocollabhost.exe", "lark.exe", "feishu.exe", "telegram.exe",
    "viber.exe", "whatsapp.exe",
}
VIDEO_APPS = {
    "vlc.exe", "mpc-hc.exe", "mpc-hc64.exe", "mpc-be64.exe", "potplayermini64.exe", "potplayermini.exe",
    "kmplayer.exe", "mpv.exe", "video.ui.exe", "wmplayer.exe", "netflix.exe", "fptplay.exe",
}
BROWSERS = {
    "chrome.exe", "msedge.exe", "firefox.exe", "brave.exe", "opera.exe", "browser.exe", "coccoc.exe",
    "vivaldi.exe", "arc.exe", "zen.exe",
}
GRACE = 2.5  # giây: giữ trạng thái khi bài hát tạm lặng, tránh nhấp nháy

ole32 = ctypes.WinDLL("ole32")
kernel32 = ctypes.WinDLL("kernel32")
c_void_p, POINTER, byref = ctypes.c_void_p, ctypes.POINTER, ctypes.byref


class GUID(ctypes.Structure):
    _fields_ = [("d1", ctypes.c_ulong), ("d2", ctypes.c_ushort), ("d3", ctypes.c_ushort),
                ("d4", ctypes.c_ubyte * 8)]


ole32.CLSIDFromString.argtypes = [ctypes.c_wchar_p, POINTER(GUID)]
ole32.CoInitializeEx.argtypes = [c_void_p, wt.DWORD]
ole32.CoCreateInstance.argtypes = [POINTER(GUID), c_void_p, wt.DWORD, POINTER(GUID), POINTER(c_void_p)]
kernel32.OpenProcess.restype = wt.HANDLE
kernel32.OpenProcess.argtypes = [wt.DWORD, wt.BOOL, wt.DWORD]
kernel32.QueryFullProcessImageNameW.argtypes = [wt.HANDLE, wt.DWORD, wt.LPWSTR, POINTER(wt.DWORD)]
kernel32.CloseHandle.argtypes = [wt.HANDLE]


def _guid(s):
    g = GUID()
    ole32.CLSIDFromString("{" + s + "}", byref(g))
    return g


CLSID_MMDeviceEnumerator = _guid("BCDE0395-E52F-467C-8E3D-C4579291692E")
IID_IMMDeviceEnumerator = _guid("A95664D2-9614-4F35-A746-DE8DB63617E6")
IID_IAudioSessionManager2 = _guid("77AA99A0-1BD6-484F-8BC7-2C654C9A9B6F")
IID_IAudioSessionControl2 = _guid("BFB7FF88-7239-4FC9-8FA2-07C950BE9C6D")
IID_IAudioMeterInformation = _guid("C02216F6-8C67-4B5B-9D00-D008E73E0064")
CLSCTX_ALL = 0x17


def _com(ptr, index, argtypes, *args):
    """Gọi hàm thứ `index` trong bảng vtable của đối tượng COM."""
    vtbl = ctypes.cast(ptr, POINTER(POINTER(c_void_p))).contents
    fn = ctypes.WINFUNCTYPE(ctypes.c_long, c_void_p, *argtypes)(vtbl[index])
    hr = fn(ptr, *args)
    if hr < 0:
        raise OSError(f"HRESULT 0x{hr & 0xFFFFFFFF:08X}")
    return hr


def _release(ptr):
    if ptr:
        vtbl = ctypes.cast(ptr, POINTER(POINTER(c_void_p))).contents
        ctypes.WINFUNCTYPE(ctypes.c_ulong, c_void_p)(vtbl[2])(ptr)


def _qi(ptr, iid):
    out = c_void_p()
    _com(ptr, 0, (POINTER(GUID), POINTER(c_void_p)), byref(iid), byref(out))
    return out.value


_name_cache = {}


def _process_name(pid):
    if pid in _name_cache:
        return _name_cache[pid]
    name = ""
    h = kernel32.OpenProcess(0x1000, False, pid)  # PROCESS_QUERY_LIMITED_INFORMATION
    if h:
        buf = ctypes.create_unicode_buffer(520)
        size = wt.DWORD(520)
        if kernel32.QueryFullProcessImageNameW(h, 0, buf, byref(size)):
            name = os.path.basename(buf.value).lower()
        kernel32.CloseHandle(h)
    if len(_name_cache) > 500:
        _name_cache.clear()
    _name_cache[pid] = name
    return name


class AudioWatcher:
    """Chạy nền. Đọc các thuộc tính: kind ('music'|'video'|'call'|None), app, level, beat."""

    def __init__(self, browser_kind=lambda: "music"):
        self.browser_kind = browser_kind
        self.enabled = True
        self.extra = {}  # {"music"|"call"|"video": set(tên .exe)} do người dùng tự thêm trong Tuỳ chỉnh
        self.kind, self.app, self.level, self.beat = None, "", 0.0, 0.0
        self._stop = False

    def start(self):
        threading.Thread(target=self._run, name="audio", daemon=True).start()

    def stop(self):
        self._stop = True

    def classify(self, name):
        for kind in ("call", "music", "video"):
            if name in self.extra.get(kind, ()):
                return kind
        if name in MUSIC_APPS:
            return "music"
        if name in CALL_APPS:
            return "call"
        if name in VIDEO_APPS:
            return "video"
        if name in BROWSERS:
            k = self.browser_kind()
            return k if k in ("music", "video") else None
        return None

    def _sessions(self, enumerator):
        """Trả về [(meter_ptr, loại, tên app)] cho các phiên đang hoạt động."""
        out = []
        device = manager = sess_enum = None
        try:
            device = c_void_p()
            _com(enumerator, 4, (ctypes.c_int, ctypes.c_int, POINTER(c_void_p)), 0, 1, byref(device))
            device = device.value
            manager = c_void_p()
            _com(device, 3, (POINTER(GUID), wt.DWORD, c_void_p, POINTER(c_void_p)),
                 byref(IID_IAudioSessionManager2), CLSCTX_ALL, None, byref(manager))
            manager = manager.value
            sess_enum = c_void_p()
            _com(manager, 5, (POINTER(c_void_p),), byref(sess_enum))
            sess_enum = sess_enum.value
            count = ctypes.c_int()
            _com(sess_enum, 3, (POINTER(ctypes.c_int),), byref(count))
            for i in range(count.value):
                ctrl = ctrl2 = None
                try:
                    ctrl = c_void_p()
                    _com(sess_enum, 4, (ctypes.c_int, POINTER(c_void_p)), i, byref(ctrl))
                    ctrl = ctrl.value
                    state = ctypes.c_int()
                    _com(ctrl, 3, (POINTER(ctypes.c_int),), byref(state))
                    if state.value != 1:  # chỉ lấy phiên đang Active
                        continue
                    ctrl2 = _qi(ctrl, IID_IAudioSessionControl2)
                    pid = wt.DWORD()
                    _com(ctrl2, 14, (POINTER(wt.DWORD),), byref(pid))
                    name = _process_name(pid.value) if pid.value else ""
                    kind = self.classify(name)
                    if kind:
                        out.append((_qi(ctrl, IID_IAudioMeterInformation), kind, name))
                except OSError:
                    pass
                finally:
                    _release(ctrl2)
                    _release(ctrl)
        except OSError:
            pass
        finally:
            _release(sess_enum)
            _release(manager)
            _release(device)
        return out

    def _run(self):
        ole32.CoInitializeEx(None, 0)
        enumerator = c_void_p()
        try:
            _com_ok = ole32.CoCreateInstance(byref(CLSID_MMDeviceEnumerator), None, CLSCTX_ALL,
                                             byref(IID_IMMDeviceEnumerator), byref(enumerator))
        except OSError:
            _com_ok = -1
        if _com_ok < 0 or not enumerator.value:
            return
        enumerator = enumerator.value
        sessions, last_refresh = [], 0.0
        last_seen, last_app = {}, {}
        env = 0.0
        while not self._stop:
            now = time.monotonic()
            if not self.enabled:
                for m, _, _ in sessions:
                    _release(m)
                sessions = []
                self.kind, self.level = None, 0.0
                time.sleep(0.5)
                continue
            if now - last_refresh > 1.0:  # làm mới danh sách phiên mỗi giây
                for m, _, _ in sessions:
                    _release(m)
                sessions = self._sessions(enumerator)
                last_refresh = now
            peaks = {}
            for meter, kind, name in sessions:
                v = ctypes.c_float()
                try:
                    _com(meter, 3, (POINTER(ctypes.c_float),), byref(v))
                except OSError:
                    continue
                if v.value > 0.01:
                    last_seen[kind] = now
                    last_app[kind] = name
                    peaks[kind] = max(peaks.get(kind, 0.0), v.value)
            kind = next((k for k in ("call", "music", "video") if now - last_seen.get(k, -99) < GRACE), None)
            level = peaks.get(kind, 0.0) if kind else 0.0
            # Bắt nhịp đơn giản: âm lượng vọt lên cao hơn mức trung bình gần đây
            if kind in ("music", "video") and level > 0.05 and level > env * 1.3 and now - self.beat > 0.28:
                self.beat = now
            env = env * 0.92 + level * 0.08
            self.kind, self.level = kind, level
            self.app = last_app.get(kind, "") if kind else ""
            time.sleep(0.05)
        for m, _, _ in sessions:
            _release(m)
        _release(enumerator)
