"""Cửa sổ "Tuỳ chỉnh" của Thú Gõ Phím: 4 tab + khung xem trước trực tiếp.

Mọi thay đổi áp dụng ngay lên linh vật (và khung xem trước). "Lưu" ghi vào settings.json,
"Huỷ" trả lại như lúc mở cửa sổ. Phần màu sắc & hoa văn tự dựng lại theo linh vật đang chọn.
"""
import copy
import sys
import tkinter as tk
from tkinter import colorchooser, messagebox, simpledialog, ttk


def _fg_for(bg):
    r, g, b = (int(bg[i:i + 2], 16) for i in (1, 3, 5))
    return "#000000" if (0.299 * r + 0.587 * g + 0.114 * b) > 140 else "#ffffff"


class SettingsWindow:
    def __init__(self, pet):
        self.pet = pet
        self.core = sys.modules[type(pet).__module__]
        self.backup = copy.deepcopy(pet.st)
        self.bindings = []        # (var, section, key) cố định
        self.swatches = []        # (button, section, key) cố định
        self.look_bindings = []   # phần "Màu sắc / Hoa văn" dựng lại theo linh vật
        self.look_swatches = []
        self.built_species = None
        # Khoá ghi trong lúc tạo giao diện: tk.Scale tự ghi giá trị tối thiểu vào biến khi được tạo.
        self._loading = True

        win = self.win = tk.Toplevel(pet.root)
        win.title(self._title())
        win.attributes("-topmost", True)
        win.resizable(False, False)
        win.protocol("WM_DELETE_WINDOW", self.on_close)
        style = ttk.Style(win)
        style.configure("TNotebook.Tab", padding=(12, 4))

        body = ttk.Frame(win, padding=10)
        body.pack(fill="both", expand=True)
        nb = ttk.Notebook(body)
        nb.grid(row=0, column=0, sticky="nsew")
        self.tab_look(nb)
        self.tab_acc(nb)
        self.tab_fx(nb)
        self.tab_beh(nb)
        self.build_preview(body)

        bar = ttk.Frame(body, padding=(0, 10, 0, 0))
        bar.grid(row=1, column=0, columnspan=2, sticky="ew")
        ttk.Button(bar, text="Khôi phục mặc định", command=self.reset_defaults).pack(side="left")
        ttk.Button(bar, text="Lưu", command=self.save).pack(side="right")
        ttk.Button(bar, text="Huỷ", command=lambda: self.cancel(close=True)).pack(side="right", padx=6)

        self.reload()
        win.update_idletasks()
        x = pet.root.winfo_rootx() - win.winfo_width() - 20
        y = max(20, pet.root.winfo_rooty() + pet.root.winfo_height() - win.winfo_height())
        win.geometry(f"+{max(20, x)}+{y}")

    # ---------- tiện ích ----------
    def _title(self):
        return f"Tuỳ chỉnh – {self.pet.st['name'] or self.pet.sp.DEFAULT_NAME} ({self.pet.sp.NAME})"

    def _section(self, section):
        return self.pet.st if section is None else self.pet.st[section]

    def bind(self, var, section, key, cast=None, after=None, store=None):
        def on_write(*_):
            if self._loading:
                return
            try:
                v = var.get()
            except tk.TclError:
                return
            sec = self._section(section)
            if key not in sec:
                return
            sec[key] = cast(v) if cast else v
            if section == "look":
                self.mark_custom()
            if after:
                after()
        var.trace_add("write", on_write)
        (self.bindings if store is None else store).append((var, section, key))
        return var

    def swatch(self, parent, section, key, after=None, store=None):
        b = tk.Button(parent, width=4, relief="groove", bd=2, cursor="hand2")

        def pick():
            cur = self._section(section)[key]
            res = colorchooser.askcolor(color=cur, parent=self.win, title="Chọn màu")
            if res and res[1]:
                self._section(section)[key] = res[1].lower()
                b.config(bg=res[1], activebackground=res[1])
                if section == "look":
                    self.mark_custom()
                if after:
                    after()
        b.config(command=pick)
        (self.swatches if store is None else store).append((b, section, key))
        return b

    def mark_custom(self):
        self.pet.st["preset"] = ""
        self.pet.v_preset.set("")

    def runtime(self):
        self.pet.apply_runtime()

    def row(self, parent, r, text):
        ttk.Label(parent, text=text).grid(row=r, column=0, sticky="w", padx=(0, 10), pady=3)

    def reload(self):
        """Đọc lại toàn bộ giá trị từ pet.st vào các ô điều khiển."""
        self._loading = True
        try:
            if self.built_species != self.pet.st["species"]:
                self.build_look_fields()
            for var, section, key in self.bindings + self.look_bindings:
                sec = self._section(section)
                if key in sec:
                    var.set(sec[key])
            for b, section, key in self.swatches + self.look_swatches:
                col = self._section(section).get(key)
                if col:
                    b.config(bg=col, activebackground=col)
            self.build_presets()
            self.win.title(self._title())
            self.on_birthday()
        finally:
            self._loading = False

    # ---------- Tab 1: Ngoại hình ----------
    def tab_look(self, nb):
        f = ttk.Frame(nb, padding=12)
        nb.add(f, text="Ngoại hình")
        self.row(f, 0, "Linh vật:")
        sp_row = ttk.Frame(f)
        sp_row.grid(row=0, column=1, columnspan=3, sticky="w")
        self.species_var = self.bind(tk.StringVar(), None, "species")
        self.species_var.trace_remove("write", self.species_var.trace_info()[0][1])  # tự xử lý bên dưới
        for key, mod in self.core.SPECIES.items():
            ttk.Radiobutton(sp_row, text=mod.NAME, variable=self.species_var, value=key,
                            command=lambda k=key: self.pet.switch_species(k)).pack(side="left", padx=(0, 10))

        self.row(f, 1, "Tên:")
        name = self.bind(tk.StringVar(), None, "name", after=lambda: self.win.title(self._title()))
        ttk.Entry(f, textvariable=name, width=22).grid(row=1, column=1, columnspan=3, sticky="w")

        self.row(f, 2, "Mẫu có sẵn:")
        self.preset_frame = ttk.Frame(f)
        self.preset_frame.grid(row=2, column=1, columnspan=3, sticky="w", pady=3)

        self.colors_frame = ttk.LabelFrame(f, text="Màu sắc", padding=8)
        self.colors_frame.grid(row=3, column=0, columnspan=4, sticky="ew", pady=(8, 4))
        self.options_frame = ttk.LabelFrame(f, text="Hoa văn & dáng", padding=8)
        self.options_frame.grid(row=4, column=0, columnspan=4, sticky="ew", pady=4)

        v = ttk.LabelFrame(f, text="Vóc dáng (không đổi theo mẫu màu)", padding=8)
        v.grid(row=5, column=0, columnspan=4, sticky="ew", pady=4)
        lo, hi = self.core.BODY_RANGE
        ttk.Label(v, text="Thân (thon ← → mập) %:").grid(row=0, column=0, sticky="w")
        tk.Scale(v, from_=lo, to=hi, resolution=5, orient="horizontal", length=180,
                 variable=self.bind(tk.IntVar(), "shape", "body", int)).grid(row=0, column=1, sticky="w")
        lo, hi = self.core.HEAD_RANGE
        ttk.Label(v, text="Cỡ đầu %:").grid(row=1, column=0, sticky="w")
        tk.Scale(v, from_=lo, to=hi, resolution=5, orient="horizontal", length=180,
                 variable=self.bind(tk.IntVar(), "shape", "head", int)).grid(row=1, column=1, sticky="w")
        ttk.Label(v, text="Mẹo: Shift + lăn chuột trên linh vật = thân, Ctrl + Shift + lăn = đầu.",
                  foreground="#868e96").grid(row=2, column=0, columnspan=2, sticky="w", pady=(4, 0))

        b = ttk.Frame(f)
        b.grid(row=6, column=0, columnspan=4, sticky="w", pady=(8, 0))
        ttk.Button(b, text="⚄ Ngẫu nhiên", command=self.randomize).pack(side="left")
        ttk.Button(b, text="Lưu thành mẫu của tôi…", command=self.save_preset).pack(side="left", padx=6)
        ttk.Label(f, text="Mẹo: chuột phải vào một mẫu tự tạo để xoá. Mỗi linh vật giữ màu & tên riêng.",
                  foreground="#868e96").grid(row=7, column=0, columnspan=4, sticky="w", pady=(6, 0))

    def build_look_fields(self):
        """Dựng lại ô màu & tuỳ chọn hoa văn theo linh vật đang chọn."""
        sp = self.pet.sp
        for frame in (self.colors_frame, self.options_frame):
            for w in frame.winfo_children():
                w.destroy()
        self.look_bindings, self.look_swatches = [], []
        for i, (label, key) in enumerate(sp.COLOR_FIELDS):
            r, cidx = divmod(i, 2)
            ttk.Label(self.colors_frame, text=label + ":").grid(row=r, column=cidx * 2, sticky="w",
                                                                padx=(0, 6), pady=3)
            self.swatch(self.colors_frame, "look", key, store=self.look_swatches).grid(
                row=r, column=cidx * 2 + 1, sticky="w", padx=(0, 18))
        for r, field in enumerate(sp.OPTION_FIELDS):
            kind = field[0]
            if kind == "radio":
                _, key, label, options = field
                is_bool = isinstance(options[0][0], bool)
                var = self.bind(tk.BooleanVar() if is_bool else tk.StringVar(), "look", key,
                                store=self.look_bindings)
                ttk.Label(self.options_frame, text=label).grid(row=r, column=0, sticky="w", pady=2)
                for j, (val, text) in enumerate(options):
                    ttk.Radiobutton(self.options_frame, text=text, variable=var, value=val).grid(
                        row=r, column=1 + j, sticky="w", padx=(0, 10))
            else:  # checks
                _, label, items = field
                ttk.Label(self.options_frame, text=label).grid(row=r, column=0, sticky="w", pady=2)
                for j, (key, text) in enumerate(items):
                    var = self.bind(tk.BooleanVar(), "look", key, store=self.look_bindings)
                    ttk.Checkbutton(self.options_frame, text=text, variable=var).grid(
                        row=r, column=1 + j, sticky="w", padx=(0, 10))
        self.built_species = self.pet.st["species"]

    def build_presets(self):
        for w in self.preset_frame.winfo_children():
            w.destroy()
        presets = self.pet.all_presets()
        for i, (name, look) in enumerate(presets.items()):
            custom = name in self.pet.st["custom_presets"]
            selected = name == self.pet.st["preset"]
            b = tk.Button(self.preset_frame, text=name, bg=look["fur"], fg=_fg_for(look["fur"]),
                          activebackground=look["fur"], relief="sunken" if selected else "raised",
                          bd=3 if selected else 1, padx=6, cursor="hand2",
                          command=lambda n=name: self.apply_preset(n))
            b.grid(row=i // 4, column=i % 4, padx=2, pady=2, sticky="ew")
            if custom:
                b.bind("<Button-3>", lambda e, n=name: self.delete_preset(n))

    def apply_preset(self, name):
        self.pet.apply_preset(name)  # pet sẽ gọi lại self.reload()
        self.pet.v_preset.set(name)

    def save_preset(self):
        name = simpledialog.askstring("Lưu mẫu", "Đặt tên cho mẫu này:", parent=self.win)
        if not name:
            return
        name = name.strip()[:20]
        if name in self.pet.sp.PRESETS:
            messagebox.showinfo("Lưu mẫu", "Tên này trùng với mẫu có sẵn, hãy chọn tên khác.", parent=self.win)
            return
        self.pet.st["custom_presets"][name] = dict(self.pet.st["look"])
        self.pet.st["preset"] = name
        self.pet.apply_runtime()
        self.reload()

    def delete_preset(self, name):
        if messagebox.askyesno("Xoá mẫu", f"Xoá mẫu “{name}”?", parent=self.win):
            self.pet.st["custom_presets"].pop(name, None)
            if self.pet.st["preset"] == name:
                self.pet.st["preset"] = ""
            self.pet.apply_runtime()
            self.reload()

    def randomize(self):
        self.pet.st["look"] = self.pet.sp.random_look()
        self.mark_custom()
        self.reload()

    # ---------- Tab 2: Phụ kiện ----------
    def tab_acc(self, nb):
        f = ttk.Frame(nb, padding=12)
        nb.add(f, text="Phụ kiện")

        g = ttk.LabelFrame(f, text="Vòng cổ", padding=8)
        g.grid(row=0, column=0, sticky="ew", pady=4)
        ttk.Checkbutton(g, text="Đeo vòng cổ", variable=self.bind(tk.BooleanVar(), "acc", "collar")).grid(
            row=0, column=0, sticky="w")
        ttk.Label(g, text="Màu:").grid(row=0, column=1, sticky="e", padx=(20, 6))
        self.swatch(g, "acc", "collar_color").grid(row=0, column=2, sticky="w")
        charm = self.bind(tk.StringVar(), "acc", "charm")
        ttk.Label(g, text="Mặt dây:").grid(row=1, column=0, sticky="w", pady=(6, 0))
        for i, (val, label) in enumerate((("none", "Không"), ("bell", "Chuông"), ("tag", "Thẻ tên"))):
            ttk.Radiobutton(g, text=label, variable=charm, value=val).grid(row=1, column=1 + i, sticky="w",
                                                                            pady=(6, 0))

        g = ttk.LabelFrame(f, text="Tai nghe (khi nghe nhạc / họp)", padding=8)
        g.grid(row=1, column=0, sticky="ew", pady=4)
        ttk.Label(g, text="Màu tai nghe:").grid(row=0, column=0, sticky="w", padx=(0, 6))
        self.swatch(g, "acc", "hp_color").grid(row=0, column=1, sticky="w")

        g = ttk.LabelFrame(f, text="Kính (khi làm việc)", padding=8)
        g.grid(row=2, column=0, sticky="ew", pady=4)
        glasses = self.bind(tk.StringVar(), "acc", "glasses")
        for i, (val, label) in enumerate((("round", "Tròn"), ("square", "Vuông"), ("none", "Không đeo"))):
            ttk.Radiobutton(g, text=label, variable=glasses, value=val).grid(row=0, column=i, sticky="w",
                                                                              padx=(0, 14))

        g = ttk.LabelFrame(f, text="Mũ", padding=8)
        g.grid(row=3, column=0, sticky="ew", pady=4)
        hat = self.bind(tk.StringVar(), "acc", "hat")
        for i, (val, label) in enumerate((("none", "Không"), ("bow", "Nơ"), ("beanie", "Mũ len"))):
            ttk.Radiobutton(g, text=label, variable=hat, value=val).grid(row=0, column=i, sticky="w",
                                                                          padx=(0, 14))
        ttk.Label(g, text="Màu:").grid(row=0, column=3, sticky="e", padx=(6, 6))
        self.swatch(g, "acc", "hat_color").grid(row=0, column=4, sticky="w")
        ttk.Label(f, text="Mẹo: dùng “Xem thử” bên phải để thấy kính, tai nghe ở từng tâm trạng.",
                  foreground="#868e96").grid(row=4, column=0, sticky="w", pady=(6, 0))

    # ---------- Tab 3: Hiệu ứng ----------
    def tab_fx(self, nb):
        f = ttk.Frame(nb, padding=12)
        nb.add(f, text="Hiệu ứng")
        g = ttk.LabelFrame(f, text="Hiện hiệu ứng", padding=8)
        g.grid(row=0, column=0, sticky="ew", pady=4)
        items = [("labels", "Tên phím nổi lên"), ("notes", "Nốt nhạc ♪"), ("hearts", "Tim khi xoa đầu ♥"),
                 ("sweat", "Mồ hôi khi gõ nhanh"), ("combo", "Combo ★"), ("bubbles", "Bong bóng thoại"),
                 ("bursts", "“bụp!” khi Enter")]
        for i, (key, label) in enumerate(items):
            ttk.Checkbutton(g, text=label, variable=self.bind(tk.BooleanVar(), "fx", key)).grid(
                row=i // 2, column=i % 2, sticky="w", padx=(0, 20), pady=2)

        g = ttk.LabelFrame(f, text="Cửa sổ", padding=8)
        g.grid(row=1, column=0, sticky="ew", pady=4)
        ttk.Label(g, text="Độ đậm (%):").grid(row=0, column=0, sticky="w")
        tk.Scale(g, from_=30, to=100, resolution=5, orient="horizontal", length=220,
                 variable=self.bind(tk.IntVar(), "fx", "opacity", int, self.runtime)).grid(row=0, column=1, sticky="w")
        ttk.Label(g, text="Kích thước (%):").grid(row=1, column=0, sticky="w")
        tk.Scale(g, from_=self.core.SCALE_MIN, to=self.core.SCALE_MAX, resolution=5, orient="horizontal",
                 length=220, variable=self.bind(tk.IntVar(), "fx", "scale", int, self.runtime)).grid(
            row=1, column=1, sticky="w")
        ttk.Label(g, text="Mẹo: giữ Ctrl + lăn chuột trên linh vật để phóng to/thu nhỏ nhanh.",
                  foreground="#868e96").grid(row=5, column=0, columnspan=2, sticky="w", pady=(4, 0))
        ttk.Checkbutton(g, text="Mờ đi khi rê chuột qua (đỡ che màn hình)",
                        variable=self.bind(tk.BooleanVar(), "fx", "fade_hover", None, self.runtime)).grid(
            row=2, column=0, columnspan=2, sticky="w", pady=2)
        ttk.Checkbutton(g, text="Luôn nằm trên cùng",
                        variable=self.bind(tk.BooleanVar(), None, "topmost", None, self.runtime)).grid(
            row=3, column=0, columnspan=2, sticky="w", pady=2)
        ttk.Checkbutton(g, text="Chế độ riêng tư (ẩn tên phím và hiệu ứng phím đặc biệt)",
                        variable=self.bind(tk.BooleanVar(), None, "privacy", None, self.runtime)).grid(
            row=4, column=0, columnspan=2, sticky="w", pady=2)

        g = ttk.LabelFrame(f, text="Ngày lễ & giờ trong ngày", padding=8)
        g.grid(row=2, column=0, sticky="ew", pady=4)
        ttk.Checkbutton(g, text="Trang phục ngày lễ (Năm mới, Tết, Trung thu, Halloween, Noel, sinh nhật)",
                        variable=self.bind(tk.BooleanVar(), "fun", "occasions", None, self.refresh_fun)).grid(
            row=0, column=0, columnspan=3, sticky="w", pady=2)
        ttk.Checkbutton(g, text="Theo giờ trong ngày (cà phê buổi sáng, cơm trưa, nhắc ngủ khi khuya)",
                        variable=self.bind(tk.BooleanVar(), "fun", "daytime", None, self.refresh_fun)).grid(
            row=1, column=0, columnspan=3, sticky="w", pady=2)
        ttk.Label(g, text="Sinh nhật của bạn (ngày/tháng):").grid(row=2, column=0, sticky="w", pady=(6, 0))
        self.bday_var = self.bind(tk.StringVar(), "fun", "birthday", None, self.on_birthday)
        ttk.Entry(g, textvariable=self.bday_var, width=8).grid(row=2, column=1, sticky="w", padx=6, pady=(6, 0))
        self.bday_hint = ttk.Label(g, text="", foreground="#868e96")
        self.bday_hint.grid(row=2, column=2, sticky="w", pady=(6, 0))

    # ---------- Tab 4: Hành vi ----------
    def tab_beh(self, nb):
        f = ttk.Frame(nb, padding=12)
        nb.add(f, text="Hành vi")
        g = ttk.LabelFrame(f, text="Phản ứng", padding=8)
        g.grid(row=0, column=0, sticky="ew", pady=4)
        rows = [("Đi ngủ sau (giây):", "sleep_after", 10, 600, 10),
                ("Hiện combo từ (phím):", "combo_min", 10, 100, 5),
                ("Đổ mồ hôi khi gõ (phím/giây):", "sweat_kps", 3, 12, 1),
                ("Gãi đầu khi sửa (số lần / 3 giây):", "fix_count", 2, 10, 1)]
        for r, (label, key, lo, hi, step) in enumerate(rows):
            ttk.Label(g, text=label).grid(row=r, column=0, sticky="w")
            tk.Scale(g, from_=lo, to=hi, resolution=step, orient="horizontal", length=200,
                     variable=self.bind(tk.IntVar(), "beh", key, int)).grid(row=r, column=1, sticky="w")

        g = ttk.LabelFrame(f, text="Nhận biết âm thanh", padding=8)
        g.grid(row=1, column=0, sticky="ew", pady=4)
        ttk.Checkbutton(g, text="Nhận biết nhạc / họp / video",
                        variable=self.bind(tk.BooleanVar(), "beh", "audio", None, self.runtime)).grid(
            row=0, column=0, columnspan=4, sticky="w")
        browser = self.bind(tk.StringVar(), "beh", "browser", None, self.runtime)
        ttk.Label(g, text="Trình duyệt phát tiếng là:").grid(row=1, column=0, sticky="w", pady=3)
        for i, (val, label) in enumerate(self.core.BROWSER_KINDS.items()):
            ttk.Radiobutton(g, text=label, variable=browser, value=val).grid(row=1, column=1 + i, sticky="w")
        for r, (key, label) in enumerate((("music_apps", "Thêm app nhạc:"), ("call_apps", "Thêm app họp:"),
                                          ("video_apps", "Thêm app video:")), start=2):
            ttk.Label(g, text=label).grid(row=r, column=0, sticky="w", pady=2)
            ttk.Entry(g, width=34, textvariable=self.bind(tk.StringVar(), "beh", key, None, self.runtime)).grid(
                row=r, column=1, columnspan=3, sticky="w")
        ttk.Label(g, text="Gõ tên app (trên Windows là tên file .exe), cách nhau bằng dấu phẩy. Ví dụ: mymusic, foo",
                  foreground="#868e96").grid(row=5, column=0, columnspan=4, sticky="w", pady=(4, 0))

        g = ttk.LabelFrame(f, text="Hệ thống", padding=8)
        g.grid(row=2, column=0, sticky="ew", pady=4)
        plat = self.core.platforms
        ttk.Checkbutton(g, text=f"{plat.AUTOSTART_LABEL} (áp dụng khi bấm Lưu)",
                        variable=self.bind(tk.BooleanVar(), "beh", "autostart"),
                        state="normal" if self.core.AUTOSTART_SUPPORTED else "disabled").grid(
            row=0, column=0, sticky="w")
        ttk.Checkbutton(g, text="Tự ẩn khi có app toàn màn hình (xem phim, trình chiếu, chơi game)",
                        variable=self.bind(tk.BooleanVar(), "beh", "autohide", None, self.runtime),
                        state="normal" if plat.fullscreen_on else "disabled").grid(row=1, column=0, sticky="w")
        if plat.NOTE:
            ttk.Label(g, text=plat.NOTE + ".", foreground="#868e96").grid(row=2, column=0, sticky="w", pady=(4, 0))

        g = ttk.LabelFrame(f, text="Nhắc nghỉ ngơi", padding=8)
        g.grid(row=3, column=0, sticky="ew", pady=4)
        rng = self.core.CARE_RANGE
        for r, (on, key, text, unit) in enumerate((("break_on", "break_min", "Nhắc nghỉ giải lao sau", "phút làm liên tục"),
                                                   ("water_on", "water_min", "Nhắc uống nước mỗi", "phút"))):
            ttk.Checkbutton(g, text=text, variable=self.bind(tk.BooleanVar(), "care", on)).grid(
                row=r, column=0, sticky="w", pady=2)
            lo, hi = rng[key]
            ttk.Spinbox(g, from_=lo, to=hi, increment=5, width=5,
                        textvariable=self.bind(tk.IntVar(), "care", key, self.clamp(lo, hi))).grid(
                row=r, column=1, sticky="w", padx=6)
            ttk.Label(g, text=unit).grid(row=r, column=2, sticky="w")
        ttk.Label(g, text="Ngừng dùng máy từ 5 phút trở lên thì đếm lại từ đầu. Không nhắc khi đang họp.",
                  foreground="#868e96").grid(row=2, column=0, columnspan=3, sticky="w", pady=(4, 0))

    @staticmethod
    def clamp(lo, hi):
        return lambda v: max(lo, min(hi, int(v)))

    # ---------- Xem trước ----------
    def build_preview(self, body):
        f = ttk.LabelFrame(body, text="Xem trước", padding=8)
        f.grid(row=0, column=1, sticky="n", padx=(10, 0))
        self.PS = 0.85 * self.pet.dpi
        self.canvas = tk.Canvas(f, width=int(self.core.W * self.PS), height=int(self.core.H * self.PS),
                                bg="#eef1f5", highlightthickness=1, highlightbackground="#ced4da")
        self.canvas.pack()
        row = ttk.Frame(f)
        row.pack(fill="x", pady=(8, 0))
        ttk.Label(row, text="Xem thử:").pack(side="left")
        names = ["Tự động"] + list(self.core.MOOD_NAMES.values())
        self.mood_var = tk.StringVar(value="Tự động")
        cb = ttk.Combobox(row, textvariable=self.mood_var, values=names, state="readonly", width=22)
        cb.pack(side="left", padx=6)
        cb.bind("<<ComboboxSelected>>", self.on_mood)
        row = ttk.Frame(f)
        row.pack(fill="x", pady=(6, 0))
        ttk.Label(row, text="Xem thử dịp:").pack(side="left")
        occ = self.core.occasions
        self.occ_names = {"Tự động": None, **{v: k for k, v in occ.NAMES.items()},
                          **{v: k for k, v in occ.DAYTIME_NAMES.items()}}
        self.occ_var = tk.StringVar(value="Tự động")
        cb = ttk.Combobox(row, textvariable=self.occ_var, values=list(self.occ_names), state="readonly", width=19)
        cb.pack(side="left", padx=6)
        cb.bind("<<ComboboxSelected>>", self.on_occasion)
        ttk.Label(f, text="(Linh vật trên màn hình cũng đổi theo khi xem thử)", foreground="#868e96").pack(
            anchor="w", pady=(4, 0))

    def on_mood(self, _=None):
        label = self.mood_var.get()
        inv = {v: k for k, v in self.core.MOOD_NAMES.items()}
        self.pet.force_mood = inv.get(label)

    def on_occasion(self, _=None):
        self.pet.force_occasion = self.occ_names.get(self.occ_var.get())
        self.pet.next_fun = 0

    def refresh_fun(self):
        self.pet.next_fun = 0                     # tính lại dịp / giờ ngay

    def on_birthday(self):
        text = self.pet.st["fun"]["birthday"].strip()
        bd = self.core.occasions.parse_birthday(text) if text else None
        if text and not bd:
            self.pet.st["fun"]["birthday"] = ""   # chưa hợp lệ thì chưa dùng
            self.bday_var_hint("chưa đúng dạng, ví dụ 24/03")
        else:
            self.bday_var_hint(f"✔ ngày {bd[0]} tháng {bd[1]}" if bd else "để trống nếu không muốn")
        self.refresh_fun()

    def bday_var_hint(self, text):
        self.bday_hint.config(text=text)

    def render(self, now):
        try:
            self.pet.draw_to(self.canvas, self.PS, now)
        except tk.TclError:
            pass

    # ---------- Lưu / Huỷ ----------
    def save(self):
        st = self.pet.st
        if self.core.AUTOSTART_SUPPORTED and (
                st["beh"]["autostart"] != self.backup["beh"]["autostart"] or st["beh"]["autostart"]):
            if not self.core.set_autostart(st["beh"]["autostart"]):
                messagebox.showwarning(self.core.platforms.AUTOSTART_LABEL,
                                       "Không bật/tắt được khởi động cùng máy.", parent=self.win)
        self.core.save_settings(st)
        self.backup = copy.deepcopy(st)
        self.close()

    def cancel(self, close=False):
        pos = self.pet.st["x"], self.pet.st["y"]
        self.pet.st = copy.deepcopy(self.backup)
        self.pet.st["x"], self.pet.st["y"] = pos  # giữ vị trí nếu bạn vừa kéo linh vật
        self.pet.apply_runtime()
        if close:
            self.close()

    def on_close(self):
        if self.pet.st == self.backup:
            self.close()
            return
        ans = messagebox.askyesnocancel("Tuỳ chỉnh", "Lưu các thay đổi?", parent=self.win)
        if ans is None:
            return
        self.save() if ans else self.cancel(close=True)

    def reset_defaults(self):
        if not messagebox.askyesno("Khôi phục mặc định",
                                   "Đưa mọi tuỳ chỉnh về mặc định? (Giữ lại mẫu tự tạo và vị trí)",
                                   parent=self.win):
            return
        st = self.pet.st
        sp_key = st["species"]
        keep = dict(x=st["x"], y=st["y"], custom_presets=st["custom_presets"], saved=st["saved"])
        st.clear()
        st.update(copy.deepcopy(self.core.DEFAULTS))
        st.update(copy.deepcopy(self.core.species_defaults(sp_key)))
        st.update(keep)
        st["species"] = sp_key
        self.pet.apply_runtime()
        self.reload()

    def close(self):
        self.pet.force_mood = None
        self.pet.force_occasion = None
        self.pet.next_fun = 0
        self.pet.settings_win = None
        try:
            self.win.destroy()
        except tk.TclError:
            pass
