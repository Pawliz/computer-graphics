"""Лабораторная №13. Отсечение многоугольника выпуклым окном."""
import os
import sys
import tkinter as tk
from pathlib import Path
from tkinter import colorchooser, filedialog, messagebox, ttk

from PIL import Image, ImageChops, ImageFilter, ImageOps, ImageTk
from processing import clip_steps, raster

W, H = 720, 480
INK, BG, TEAL = "#173550", "#edf2f6", "#006e73"
BLUE, ORANGE = "#355eac", "#c45216"
EXAMPLES = {
    "Звезда и шестиугольник": (
        [(360, 24), (444, 160), (692, 180), (508, 296), (576, 458),
         (360, 368), (144, 458), (212, 296), (28, 180), (276, 160)],
        [(190, 92), (528, 92), (610, 214), (510, 398), (190, 398), (110, 208)]),
    "Две отдельные области": (
        [(100, 60), (230, 60), (230, 340), (490, 340),
         (490, 60), (620, 60), (620, 420), (100, 420)],
        [(60, 120), (660, 120), (660, 280), (60, 280)])
}

if sys.platform == "win32":
    for key, name in (("TCL_LIBRARY", "tcl8.6"), ("TK_LIBRARY", "tk8.6")):
        lib = Path(sys.base_prefix) / "tcl" / name
        if lib.is_dir() and lib.drive == Path.cwd().drive:
            os.environ.setdefault(key, os.path.relpath(lib))


def parse(text):
    """Каждая непустая строка задаёт одну вершину растра."""
    points = []
    for row in text.splitlines():
        if row.strip():
            x, y = map(int, row.replace(",", " ").split())
            if not (0 <= x < W and 0 <= y < H):
                raise ValueError
            points.append((x, y))
    if len(points) > 1 and points[0] == points[-1]:
        points.pop()
    return points


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Лабораторная № 13 — Отсечение и заливка многоугольника")
        self.geometry("1090x688")
        self.minsize(910, 610)
        self.configure(bg=BG)
        self.active = tk.IntVar()
        self.guides = tk.BooleanVar(value=True)
        self.color = "#159d95"
        self.drag = None
        self.editors = []
        self.build()
        self.example()

    def build(self):
        style = ttk.Style(self)
        style.theme_use("clam")
        font = ("Segoe UI", -15)
        style.configure(".", font=font, background=BG, foreground=INK)
        style.configure("TButton", background="white", padding=(9, 6))
        style.configure("Fill.TButton", background=TEAL, foreground="white")
        style.map("Fill.TButton", background=[("active", "#005456")])
        top = ttk.Frame(self, padding=(14, 12))
        top.pack(fill="x")
        ttk.Label(top, text="Отсечение многоугольника",
                  font=("Segoe UI", -22, "bold")).pack(side="left")
        ttk.Button(top, text="Сохранить PNG…",
                   command=self.save).pack(side="right")
        for text, mode in [("Залить", "fill"), ("Отсечь", "clip"),
                           ("Шаг +", "step"), ("Исходные", "start")]:
            ttk.Button(top, text=text, command=lambda m=mode: self.apply(m),
                       style="Fill.TButton" if mode == "fill" else "TButton"
                       ).pack(side="right", padx=(0, 7))

        left = ttk.Frame(self)
        left.pack(side="left", fill="y", padx=14, pady=(0, 12))
        self.presets = ttk.Combobox(left, width=28, state="readonly",
                                    values=tuple(EXAMPLES))
        self.presets.current(0)
        self.presets.pack(fill="x", ipady=3)
        self.presets.bind("<<ComboboxSelected>>", self.example)
        for i, label in enumerate(("Многоугольник P", "Окно Q")):
            bar = ttk.Frame(left)
            bar.pack(fill="x", pady=(8, 3))
            ttk.Radiobutton(bar, text=label, variable=self.active,
                            value=i).pack(side="left")
            ttk.Button(bar, text="Очистить", width=8,
                       command=lambda j=i: self.replace(j, [])).pack(side="right")
            area = ttk.Frame(left)
            area.pack(fill="both", expand=True)
            edit = tk.Text(area, height=5, width=18, undo=True, bd=0, wrap="none",
                           fg=(BLUE, ORANGE)[i], font=("Consolas", -15),
                           padx=10, pady=5)
            scroll = ttk.Scrollbar(area, command=edit.yview)
            scroll.pack(side="right", fill="y")
            edit.configure(yscrollcommand=scroll.set)
            edit.pack(fill="both", expand=True)
            edit.bind("<FocusIn>", lambda e, j=i: self.active.set(j))
            edit.bind("<KeyRelease>", self.edited)
            self.editors.append(edit)
        ttk.Label(left, text="По одной паре x y в строке").pack(pady=5)
        self.swatch = tk.Button(left, command=self.choose, bd=0, fg="white",
                                font=("Segoe UI", -15, "bold"), pady=7)
        self.swatch.pack(fill="x")
        self.paint_button()

        right = ttk.Frame(self)
        right.pack(fill="both", expand=True, padx=(0, 14), pady=(0, 12))
        legend = ttk.Frame(right)
        legend.pack(fill="x", pady=(2, 10))
        for label, color in [("●  Фигура", BLUE), ("●  Окно", ORANGE),
                             ("■  Отсечение", TEAL)]:
            ttk.Label(legend, text=label, foreground=color).pack(
                side="left", padx=(0, 18))
        ttk.Checkbutton(legend, text="Исходные контуры", variable=self.guides,
                        command=self.draw).pack(side="right")
        self.xy = ttk.Label(legend, width=15, anchor="center")
        self.xy.pack(side="left")
        self.hint = ttk.Label(right, text="Щелчок добавляет вершину. "
                              "Перетаскивание меняет её положение. ПКМ удаляет.")
        self.hint.pack(side="bottom", anchor="w", pady=(5, 0))
        self.status = ttk.Label(right, font=("Segoe UI", -16, "bold"))
        self.status.pack(side="bottom", fill="x", pady=(10, 0))
        self.canvas = tk.Canvas(right, bg="#dbe4eb", highlightthickness=0)
        self.canvas.pack(fill="both", expand=True)
        self.canvas.bind("<Configure>", self.draw)
        self.canvas.bind("<Button-1>", self.press)
        self.canvas.bind("<Button-3>", self.press)
        self.canvas.bind("<B1-Motion>", self.move)
        self.canvas.bind("<Motion>", self.cursor)

    def example(self, event=None):
        for i, points in enumerate(EXAMPLES[self.presets.get()]):
            self.write(i, points)
        self.active.set(0)
        self.guides.set(True)
        self.apply("start")

    def write(self, i, points):
        edit = self.editors[i]
        edit.delete("1.0", "end")
        edit.insert("1.0", "\n".join(f"{x}  {y}" for x, y in points))

    def replace(self, i, points):
        self.write(i, points)
        self.active.set(i)
        self.edited()

    def edited(self, event=None):
        current = [t.get("1.0", "end-1c") for t in self.editors]
        if current != self.text:
            self.guides.set(True)
            self.apply("start")

    def apply(self, mode):
        old = getattr(self, "step", 0)
        self.step, self.result = 0, None
        self.text = [t.get("1.0", "end-1c") for t in self.editors]
        self.points = [[], []]
        for i, text in enumerate(self.text):
            try:
                self.points[i] = parse(text)
            except ValueError:
                self.status.configure(foreground="#af3020",
                    text="Введите целые x от 0 до 719 и y от 0 до 479.")
                self.draw()
                return
        p, q = self.points
        msg = f"Растр {W} × {H}    •    Вершины P — {len(p)}    •    Q — {len(q)}"
        self.status.configure(foreground=INK, text=msg)
        if mode != "start":
            try:
                steps = clip_steps(p, q)
            except ValueError as error:
                self.status.configure(foreground="#af3020", text=str(error))
                self.draw()
                return
            self.step = min(old+1, len(q)) if mode == "step" else len(q)
            mask = raster(steps[self.step], (W, H))
            count = mask.histogram()[255]
            self.result = Image.new("RGB", (W, H), "white")
            if self.step < len(q):
                self.result.paste("#d3efed", mask=mask)
            if mode != "fill":
                padded = ImageOps.expand(mask, 2, fill=0)
                inner = padded.filter(ImageFilter.MinFilter(5))
                mask = ImageChops.subtract(mask, inner.crop((2, 2, W+2, H+2)))
            self.result.paste(self.color if mode == "fill" else TEAL, mask=mask)
            action = "Заливка" if mode == "fill" else "Отсечение"
            size = f"{count} пикс." if count else "Нет общих пикселей"
            self.status.configure(text=f"{action}    •    "
                f"Шаг {self.step} из {len(q)}    •    {size}", foreground=TEAL)
        self.draw()

    def draw(self, event=None):
        c = self.canvas
        w, h = c.winfo_width(), c.winfo_height()
        self.scale = k = min(w / W, h / H)
        size = max(1, round(W*k)), max(1, round(H*k))
        self.left = (w-size[0]) // 2
        self.top = (h-size[1]) // 2
        c.delete("all")
        image = self.result or Image.new("RGB", (W, H), "white")
        scaled = image.resize(size, Image.Resampling.NEAREST)
        self.photo = ImageTk.PhotoImage(scaled)
        c.create_image(self.left, self.top, anchor="nw", image=self.photo)
        if self.result is not None and not self.guides.get():
            return
        for i, group in enumerate(self.points):
            color = (BLUE, ORANGE)[i]
            coords = [(self.left+k*x, self.top+k*y) for x, y in group]
            if len(coords) >= 2:
                c.create_line(coords + coords[:1], fill=color, width=2,
                              dash=(6, 4) if i or self.step else ())
            for j, (x, y) in enumerate(coords):
                c.create_oval(x-4, y-4, x+4, y+4, fill=color, outline="white")
                c.create_text(x, y-13 if y > 22 else y+14, fill=color,
                              text="PQ"[i]+str(j+1), font=("Segoe UI", -13))
        if self.step and self.step < len(self.points[1]):
            q = self.points[1]
            a, b = q[self.step-1:self.step+1]
            c.create_line(self.left+k*a[0], self.top+k*a[1],
                          self.left+k*b[0], self.top+k*b[1], width=4, fill=ORANGE)

    def location(self, event):
        return (round((event.x-self.left)/self.scale),
                round((event.y-self.top)/self.scale))

    def cursor(self, event):
        x, y = self.location(event)
        inside = 0 <= x < W and 0 <= y < H
        self.canvas.configure(cursor="crosshair" if inside else "")
        self.xy.configure(text=f"({x}, {y})" if inside else "")

    def press(self, event):
        self.drag = None
        x, y = self.location(event)
        if not (0 <= x < W and 0 <= y < H):
            return
        i = self.active.get()
        pts = self.points[i].copy()
        for j, (u, v) in enumerate(pts):
            if (u-x)**2 + (v-y)**2 < 100:
                if event.num == 3:
                    self.replace(i, pts[:j]+pts[j+1:])
                else:
                    self.drag = i, j
                return
        if event.num == 1:
            self.replace(i, pts+[(x, y)])

    def move(self, event):
        if self.drag is not None:
            i, j = self.drag
            x, y = self.location(event)
            pts = self.points[i].copy()
            if j < len(pts):
                pts[j] = max(0, min(W-1, x)), max(0, min(H-1, y))
                self.replace(i, pts)

    def paint_button(self):
        r, g, b = bytes.fromhex(self.color[1:])
        fg = "black" if 299*r + 587*g + 114*b > 145000 else "white"
        self.swatch.configure(bg=self.color, fg=fg,
                              text=f"Цвет заливки   {self.color.upper()}…")

    def choose(self):
        color = colorchooser.askcolor(self.color, parent=self,
                                      title="Цвет заливки")[1]
        if color:
            self.color = color
            self.paint_button()
            self.apply("fill")

    def save(self):
        self.edited()
        if self.result is None:
            self.apply("fill")
        if self.result is None:
            return
        path = filedialog.asksaveasfilename(defaultextension=".png",
            filetypes=[("Изображение PNG", "*.png")], initialfile="result.png")
        if path:
            try:
                self.result.save(path, format="PNG")
            except OSError as error:
                messagebox.showerror("Не удалось сохранить PNG", str(error))


if __name__ == "__main__":
    App().mainloop()
