"""Bản ghi khung hình: chỉ cập nhật những hình thực sự thay đổi lên canvas.

Trước đây mỗi khung hình xoá hết rồi tạo lại khoảng 90 hình, khiến Tk phải vẽ lại cả cửa sổ
trong suốt (khoảng 3/4 chi phí CPU). Trong khi đó thường chỉ 2–3 hình đổi giữa hai khung (đuôi vẫy, chớp mắt).

Cách dùng: trong lúc vẽ, thay canvas bằng Scene (cùng tên hàm create_*, move, scale, delete).
Scene chỉ ghi lại các lệnh. commit() so với khung trước rồi:
  - hình giống hệt: không đụng tới,
  - chỉ đổi vị trí: canvas.coords(...),
  - đổi kiểu/màu, thêm, bớt: xoá và tạo lại đúng chỗ, giữ nguyên thứ tự lớp trên/dưới.
"""
import difflib

_ROUND = 1  # làm tròn toạ độ tới 0,1 px để rung số nhỏ không gây vẽ lại


def _tags(kw):
    t = kw.pop("tags", ())
    return (t,) if isinstance(t, str) else tuple(t)


def _frozen(v):
    return tuple(v) if isinstance(v, list) else v


class Scene:
    def __init__(self, canvas):
        self.canvas = canvas
        self.items = []       # khung đang ghi: [kind, coords(list), kw(dict), tags]
        self.shown = []       # khung đang hiện: (sig, coords)
        self.ids = []         # id trên canvas, cùng thứ tự với self.shown

    # ---------- ghi lệnh (giống API của tk.Canvas) ----------
    def _add(self, kind, coords, kw):
        tags = _tags(kw)
        self.items.append([kind, [float(v) for v in coords], kw, tags])

    def create_oval(self, *c, **kw):
        self._add("oval", c, kw)

    def create_line(self, *c, **kw):
        self._add("line", c, kw)

    def create_polygon(self, *c, **kw):
        self._add("polygon", c, kw)

    def create_rectangle(self, *c, **kw):
        self._add("rectangle", c, kw)

    def create_text(self, *c, **kw):
        self._add("text", c, kw)

    def _match(self, tag):
        return [it for it in self.items if tag == "all" or tag in it[3]]

    def move(self, tag, dx, dy):
        for it in self._match(tag):
            c = it[1]
            c[0::2] = [x + dx for x in c[0::2]]
            c[1::2] = [y + dy for y in c[1::2]]

    def scale(self, tag, ox, oy, sx, sy):
        for it in self._match(tag):
            c = it[1]
            c[0::2] = [ox + (x - ox) * sx for x in c[0::2]]
            c[1::2] = [oy + (y - oy) * sy for y in c[1::2]]

    def delete(self, tag):
        if tag == "all":
            self.items = []
        else:
            self.items = [it for it in self.items if tag not in it[3]]

    # ---------- đẩy lên canvas thật ----------
    def commit(self):
        cv = self.canvas
        new = []
        for kind, coords, kw, _ in self.items:
            sig = (kind, tuple(sorted((k, _frozen(v)) for k, v in kw.items())))
            new.append((sig, tuple(round(v, _ROUND) for v in coords), kw))
        self.items = []
        old_sigs = [s for s, _ in self.shown]
        new_sigs = [s for s, _, _ in new]
        if old_sigs == new_sigs:
            ops = [("equal", 0, len(new), 0, len(new))]
        else:
            ops = difflib.SequenceMatcher(None, old_sigs, new_sigs, autojunk=False).get_opcodes()

        ids, changed = [], 0
        for op, i0, i1, j0, j1 in ops:
            if op == "equal":
                for i, j in zip(range(i0, i1), range(j0, j1)):
                    if self.shown[i][1] != new[j][1]:
                        cv.coords(self.ids[i], *new[j][1])
                        changed += 1
                    ids.append(self.ids[i])
                continue
            for i in range(i0, i1):                       # bỏ hình cũ không còn
                cv.delete(self.ids[i])
            for j in range(j0, j1):                       # tạo hình mới, đặt ngay trên hình đứng trước
                sig, coords, kw = new[j]
                iid = getattr(cv, "create_" + sig[0])(*coords, **kw)
                if ids:
                    cv.tag_raise(iid, ids[-1])
                else:
                    cv.tag_lower(iid)
                ids.append(iid)
                changed += 1
        self.shown = [(s, c) for s, c, _ in new]
        self.ids = ids
        return changed

    def reset(self):
        """Quên hết (khi canvas bị xoá từ bên ngoài)."""
        self.canvas.delete("all")
        self.shown, self.ids, self.items = [], [], []


def scene_for(canvas):
    sc = getattr(canvas, "_scene", None)
    if sc is None:
        sc = canvas._scene = Scene(canvas)
    return sc
