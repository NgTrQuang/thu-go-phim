"""Cửa sổ "Hôm nay": số liệu trong ngày và biểu đồ 7 ngày (chỉ là các con số)."""
import tkinter as tk
from tkinter import messagebox, ttk

WEEKDAYS = ("T2", "T3", "T4", "T5", "T6", "T7", "CN")


def fmt_duration(secs):
    m = int(secs // 60)
    h, m = divmod(m, 60)
    return f"{h} giờ {m:02d} phút" if h else f"{m} phút"


def fmt_int(n):
    return f"{int(n):,}".replace(",", ".")


class StatsWindow:
    ROWS = (("⌨", "Số phím đã gõ", "keys", fmt_int),
            ("⏱", "Thời gian làm việc", "work_s", fmt_duration),
            ("🎧", "Nghe nhạc", "music_s", fmt_duration),
            ("🔥", "Combo cao nhất", "best_combo", fmt_int),
            ("☕", "Số lần nghỉ giải lao", "breaks", fmt_int),
            ("🐾", "Được xoa đầu", "pets", lambda n: f"{fmt_int(n)} lần"))
    CW, CH = 360, 150

    def __init__(self, pet):
        self.pet = pet
        w = self.win = tk.Toplevel(pet.root)
        w.title(f"Hôm nay – {pet.st['name'] or pet.sp.DEFAULT_NAME}")
        w.resizable(False, False)
        w.attributes("-topmost", True)
        w.protocol("WM_DELETE_WINDOW", self.close)
        f = ttk.Frame(w, padding=14)
        f.pack(fill="both")
        self.values = {}
        for r, (ico, label, key, _) in enumerate(self.ROWS):
            ttk.Label(f, text=ico, font=("Segoe UI Emoji", 12)).grid(row=r, column=0, sticky="w", padx=(0, 6))
            ttk.Label(f, text=label).grid(row=r, column=1, sticky="w", pady=2)
            v = self.values[key] = ttk.Label(f, text="", font=("Segoe UI", 10, "bold"))
            v.grid(row=r, column=2, sticky="e", padx=(18, 0))
        ttk.Label(f, text="Thời gian làm việc 7 ngày gần nhất (phút)").grid(
            row=len(self.ROWS), column=0, columnspan=3, sticky="w", pady=(12, 4))
        self.chart = tk.Canvas(f, width=self.CW, height=self.CH, bg="#ffffff", highlightthickness=1,
                               highlightbackground="#dee2e6")
        self.chart.grid(row=len(self.ROWS) + 1, column=0, columnspan=3)
        ttk.Label(f, text="Chỉ lưu các con số theo ngày (30 ngày), không lưu phím hay chữ nào.",
                  foreground="#868e96").grid(row=len(self.ROWS) + 2, column=0, columnspan=3, sticky="w", pady=(8, 0))
        b = ttk.Frame(f)
        b.grid(row=len(self.ROWS) + 3, column=0, columnspan=3, sticky="e", pady=(10, 0))
        ttk.Button(b, text="Xoá thống kê", width=14, command=self.clear).pack(side="left", padx=4)
        ttk.Button(b, text="Đóng", command=self.close).pack(side="left")
        self.refresh()

    def refresh(self):
        if not self.win.winfo_exists():
            return
        today = self.pet.stats.today()
        for _, _, key, fmt in self.ROWS:
            self.values[key].config(text=fmt(today[key]))
        self.draw_chart()
        self.job = self.win.after(2000, self.refresh)

    def draw_chart(self):
        c, W, H = self.chart, self.CW, self.CH
        c.delete("all")
        days = self.pet.stats.last(7)
        mins = [d["work_s"] / 60 for _, d in days]
        top = max(60.0, max(mins))
        slot = W / len(days)
        base = H - 22
        for i, ((day, _), m) in enumerate(zip(days, mins)):
            x0, x1 = i * slot + 12, (i + 1) * slot - 12
            h = (base - 18) * m / top
            last = i == len(days) - 1
            c.create_rectangle(x0, base - max(h, 1), x1, base, fill="#ff922b" if last else "#74c0fc", outline="")
            c.create_text((x0 + x1) / 2, base - h - 8, text=str(int(m)), font=("Segoe UI", 8), fill="#495057")
            c.create_text((x0 + x1) / 2, base + 11, text="Hôm nay" if last else WEEKDAYS[day.weekday()],
                          font=("Segoe UI", 8, "bold" if last else "normal"), fill="#495057")
        c.create_line(4, base, W - 4, base, fill="#adb5bd")

    def clear(self):
        if messagebox.askyesno("Xoá thống kê", "Xoá toàn bộ số liệu đã đếm?", parent=self.win):
            self.pet.stats.clear()
            self.refresh_now()

    def refresh_now(self):
        self.win.after_cancel(self.job)
        self.refresh()

    def close(self):
        try:
            self.win.after_cancel(self.job)
        except Exception:
            pass
        self.win.destroy()
        self.pet.stats_win = None
