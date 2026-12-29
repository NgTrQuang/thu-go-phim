"""Nhắc nghỉ ngơi và thống kê "Hôm nay".

Không phụ thuộc Tk để dễ kiểm thử. Chỉ đếm số (số phím, số giây), không bao giờ lưu phím nào đã gõ.
"""
import datetime
import json
import os

FIELDS = ("keys", "work_s", "music_s", "best_combo", "breaks", "pets")


class Stats:
    """Số liệu theo ngày, lưu ở stats.json (giữ KEEP ngày gần nhất). Ghi đĩa tối đa mỗi SAVE_EVERY giây."""
    KEEP = 30
    SAVE_EVERY = 300

    def __init__(self, path):
        self.path = path
        self.days = {}
        self.dirty = False
        self.next_save = 0.0
        self.load()

    def load(self):
        try:
            with open(self.path, encoding="utf-8") as f:
                data = json.load(f)
        except Exception:
            data = {}
        days = data.get("days") if isinstance(data, dict) else None
        self.days = {}
        if isinstance(days, dict):
            for key, d in days.items():
                try:
                    datetime.date.fromisoformat(key)
                except (TypeError, ValueError):
                    continue
                if not isinstance(d, dict):
                    continue
                clean = dict.fromkeys(FIELDS, 0)
                for k in FIELDS:
                    v = d.get(k, 0)
                    if isinstance(v, (int, float)) and not isinstance(v, bool) and v >= 0:
                        clean[k] = v
                self.days[key] = clean

    def _day(self, date=None):
        key = (date or datetime.date.today()).isoformat()
        d = self.days.get(key)
        if d is None:
            d = self.days[key] = dict.fromkeys(FIELDS, 0)
        return d

    def add(self, field, n=1):
        self._day()[field] += n
        self.dirty = True

    def top(self, field, value):
        d = self._day()
        if value > d[field]:
            d[field] = value
            self.dirty = True

    def today(self):
        return dict(self._day())

    def last(self, n=7, today=None):
        """[(date, số liệu)] của n ngày gần nhất, cũ nhất trước; ngày không có số liệu thì toàn 0."""
        today = today or datetime.date.today()
        out = []
        for i in range(n - 1, -1, -1):
            day = today - datetime.timedelta(days=i)
            out.append((day, dict(self.days.get(day.isoformat()) or dict.fromkeys(FIELDS, 0))))
        return out

    def maybe_save(self, now):
        if self.dirty and now >= self.next_save:
            self.next_save = now + self.SAVE_EVERY
            self.save()

    def save(self):
        cutoff = (datetime.date.today() - datetime.timedelta(days=self.KEEP - 1)).isoformat()
        self.days = {k: v for k, v in self.days.items() if k >= cutoff}
        data = {"days": {k: {f: (round(v[f], 1) if isinstance(v[f], float) else v[f]) for f in FIELDS}
                         for k, v in sorted(self.days.items())}}
        try:
            os.makedirs(os.path.dirname(self.path), exist_ok=True)
            tmp = self.path + ".tmp"
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=1)
            os.replace(tmp, self.path)
            self.dirty = False
        except Exception:
            pass

    def clear(self):
        self.days = {}
        self.save()


class BreakTimer:
    """Đếm thời gian dùng máy liên tục để nhắc nghỉ / uống nước.

    - "Dùng máy" = có gõ phím hoặc rê chuột. Ngừng từ IDLE_RESET giây trở lên = đã nghỉ, đếm lại từ đầu.
    - Nhắc nghỉ: một lần khi đủ số phút, nếu vẫn làm tiếp thì nhắc lại một lần sau RENAG giây, rồi thôi
      cho tới lần nghỉ sau.
    - Chỉ nhắc lúc bạn đang dùng máy (để thấy được), không nhắc khi quiet (đang họp...) hay khi tạm tắt.
    """
    IDLE_RESET = 300
    RENAG = 600
    MIN_SESSION = 600           # làm ít nhất 10 phút rồi nghỉ mới tính là "một lần nghỉ giải lao"

    def __init__(self, now):
        self.start = self.last_active = self.last_water = now
        self.nags = 0
        self.next_nag = 0.0
        self.snooze_until = 0.0

    def worked(self, now):
        return 0.0 if now - self.last_active >= self.IDLE_RESET else now - self.start

    def update(self, now, active, quiet, care):
        out = []
        if active:
            if now - self.last_active >= self.IDLE_RESET:
                if self.last_active - self.start >= self.MIN_SESSION:
                    out.append("rested")
                self.start = self.last_water = now
                self.nags = 0
            self.last_active = now
        if not active or quiet or now < self.snooze_until:
            return out
        if care["break_on"] and now - self.start >= care["break_min"] * 60:
            if self.nags == 0 or (self.nags == 1 and now >= self.next_nag):
                self.nags += 1
                self.next_nag = now + self.RENAG
                out.append("break")
                return out
        if care["water_on"] and now - self.last_water >= care["water_min"] * 60:
            self.last_water = now
            out.append("water")
        return out

    def dismiss(self, kind):
        if kind == "break":
            self.nags = 2             # bấm vào bong bóng: thôi nhắc lại lần hai

    def snooze(self, now, secs=3600):
        self.snooze_until = now + secs

    def unsnooze(self):
        self.snooze_until = 0.0

    def snoozed(self, now):
        return now < self.snooze_until
