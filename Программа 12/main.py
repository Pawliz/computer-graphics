"""Интерактивное построение кривых и поверхностей, вариант 8."""
import os
import sys
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

import numpy as np
from processing import bezier, chaikin, cube, demo_grid, doo_sabin
from processing import grid_faces, obj_lines, save_obj

INK, GUIDE, TEAL = "#173653", "#bf501c", "#086876"
BG, WHITE = "#edf2f6", "#ffffff"
TABS = ("Кривая Чайкина", "Поверхность Безье", "Поверхность Ду-Сабина")
HINTS = ("Одна точка x y на строку",
         "Ряд сетки на строку. Точки x,y,z через пробел",
         "v x y z — вершина, f 1 2 3 … — грань")
STAGES = ("1. Точки граней", "2. Внутренние грани", "3. Полная сетка")
SAMPLES = ("0 0\n2 5\n4 1\n6 6\n8 2\n10 4\n12 0",
           "\n".join(" ".join(f"{x:g},{y:g},{z:g}" for x, y, z in row)
                     for row in demo_grid()), "\n".join(obj_lines(*cube())))

# Для установки Tcl в каталоге с кириллицей в Windows.
if sys.platform == "win32":
    for key, name in (("TCL_LIBRARY", "tcl8.6"), ("TK_LIBRARY", "tk8.6")):
        path = Path(sys.base_prefix) / "tcl" / name
        if path.is_dir() and path.drive == Path.cwd().drive:
            os.environ.setdefault(key, os.path.relpath(path))


def parse(text, mode):
    rows = [s.split() for s in text.splitlines() if s.strip()]
    try:
        if mode == 0:
            points = [[float(x), float(y), 0] for x, y in rows]
            return np.array(points), []
        if mode == 1:
            grid = [[p.split(",") for p in row] for row in rows]
            return np.array(grid, float), []
        if any(row[0] not in ("v", "f") for row in rows):
            raise ValueError
        points = [row[1:] for row in rows if row[0] == "v"]
        faces = [[int(i)-1 for i in row[1:]] for row in rows if row[0] == "f"]
        return np.array(points, float), faces
    except ValueError:
        raise ValueError("Проверьте строки ввода. " + HINTS[mode]) from None


class Application(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Лабораторная № 12 — Кривые и поверхности — Вариант 8")
        self.geometry(f"1080x{min(680, self.winfo_screenheight()-90)}")
        self.minsize(910, 555)
        self.configure(bg=BG)
        style = ttk.Style(self)
        style.theme_use("clam")
        style.configure(".", font=("Segoe UI", -15), background=BG, foreground=INK)
        style.configure("TButton", background=WHITE, padding=(10, 6))
        style.configure("Strong.TButton", background=TEAL, foreground=WHITE)
        style.map("Strong.TButton", background=[("active", "#064f5d")])
        self.mode = None
        self.level = tk.IntVar()
        self.original = tk.BooleanVar(value=True)
        self.refined = tk.BooleanVar(value=True)
        self.texts = list(SAMPLES)
        self.build()
        self.select(0)

    def build(self):
        top = ttk.Frame(self)
        top.pack(fill="x", padx=12, pady=12)
        self.tabs = []
        for i, title in enumerate(TABS):
            button = ttk.Button(top, text=title,
                                command=lambda j=i: self.select(j))
            button.pack(side="left", padx=(0, 6))
            self.tabs.append(button)
        ttk.Button(top, text="Сохранить OBJ…", command=self.export).pack(
            side="right")
        panel = ttk.Frame(self, width=350)
        panel.pack(side="left", fill="y", padx=12, pady=(0, 12))
        panel.pack_propagate(False)
        controls = ttk.Frame(panel)
        controls.pack(fill="x", pady=(5, 6))
        self.label = ttk.Label(controls, font=("Segoe UI", -16, "bold"))
        self.label.pack(side="left")
        for delta, symbol in ((1, "+"), (-1, "−")):
            ttk.Button(controls, text=symbol, width=3,
                       command=lambda d=delta: self.step(d)).pack(side="right")
            if delta == 1:
                ttk.Label(controls, textvariable=self.level, width=5,
                          anchor="center").pack(side="right")
        self.stage = ttk.Combobox(panel, state="readonly", values=STAGES,
                                  font=("Segoe UI", -15))
        self.stage.bind("<<ComboboxSelected>>", self.calculate)
        self.checks = ttk.Frame(panel)
        self.checks.pack(fill="x", pady=6)
        for name, flag, color in (("Исходные точки и рёбра", self.original, GUIDE),
                                  ("Уточнённые точки", self.refined, TEAL)):
            tk.Checkbutton(self.checks, text=name, variable=flag, bg=BG, fg=color,
                           font=("Segoe UI", -15), activebackground=BG,
                           command=self.draw).pack(anchor="w")
        ttk.Label(panel, text="Контрольные вершины",
                  font=("Segoe UI", -16, "bold")).pack(anchor="w", pady=(5, 0))
        self.hint = ttk.Label(panel, font=("Segoe UI", -14))
        self.hint.pack(anchor="w", pady=(0, 6))
        row = ttk.Frame(panel)
        row.pack(side="bottom", fill="x", pady=(8, 0))
        ttk.Button(row, text="Пример", command=self.example).pack(side="left")
        ttk.Button(row, text="Построить", style="Strong.TButton",
                   command=self.calculate).pack(side="right")
        self.editor = tk.Text(panel, font=("Consolas", -15), wrap="none",
                              padx=9, pady=7, fg=INK, relief="flat", undo=True)
        for orient, side, fill in (("horizontal", "bottom", "x"),
                                   ("vertical", "right", "y")):
            action = getattr(self.editor, fill+"view")
            bar = ttk.Scrollbar(panel, orient=orient, command=action)
            bar.pack(side=side, fill=fill)
            self.editor.configure(**{fill+"scrollcommand": bar.set})
        self.editor.pack(fill="both", expand=True)
        area = tk.Frame(self, bg=WHITE)
        area.pack(fill="both", expand=True, padx=(0, 12), pady=(0, 12))
        self.stats = tk.Label(area, bg=WHITE, fg=INK,
                              font=("Segoe UI", -18, "bold"))
        self.stats.pack(anchor="w", padx=16, pady=(12, 0))
        self.info = tk.Label(area, bg=WHITE, fg=TEAL, font=("Segoe UI", -15))
        self.info.pack(anchor="w", padx=16, pady=(0, 10), side="bottom")
        self.canvas = tk.Canvas(area, bg=WHITE, highlightthickness=0)
        self.canvas.pack(fill="both", expand=True)
        self.canvas.bind("<Configure>", self.draw)
        self.canvas.bind("<Button-1>", self.start)
        self.canvas.bind("<B1-Motion>", self.rotate)

    def select(self, mode):
        if self.mode is not None:
            self.texts[self.mode] = self.editor.get("1.0", "end-1c")
        self.mode = mode
        for i, tab in enumerate(self.tabs):
            tab.configure(style="Strong.TButton" if i == mode else "TButton")
        self.angle = np.array([(0., 90.), (23., 47.), (32., 25.)][mode])
        self.stage.pack_forget()
        if mode == 2:
            self.stage.pack(before=self.checks, fill="x", pady=(6, 0))
        self.stage.current(2)
        self.hint.configure(text=HINTS[mode])
        self.label.configure(
            text="Разбиений по u и v" if mode == 1 else "Итерации")
        self.level.set((2, 12, 1)[mode])
        self.load(self.texts[mode])

    def example(self):
        self.load(SAMPLES[self.mode])

    def load(self, text):
        self.editor.delete("1.0", "end")
        self.editor.insert("1.0", text)
        self.editor.edit_reset()
        self.calculate()

    def step(self, delta):
        value = self.level.get()+delta
        if (0 if not self.mode else 1) <= value <= (9, 48, 4)[self.mode]:
            self.level.set(value)
            self.calculate()

    def calculate(self, event=None):
        n = self.level.get()
        self.result = None
        try:
            p, faces = parse(self.editor.get("1.0", "end"), self.mode)
            if not np.isfinite(p).all() or np.any(np.abs(p) > 1e12):
                raise ValueError(
                    "Нужны конечные координаты по модулю не более 10¹².")
            if self.mode == 0:
                q, mesh = chaikin(p, n), []
                message = f"Звеньев исходной ломаной — {len(p)-1}"
            elif self.mode == 1:
                q, mesh = bezier(p, n)
                faces = grid_faces(*p.shape[:2])
                message = f"Сетка {len(p)} × {len(p[0])}     •     Шаг 1/{n}"
                p = p.reshape(-1, 3)
            else:
                previous = doo_sabin(p, faces, n-1)
                q, mesh = doo_sabin(*previous)
                stage = self.stage.current()
                if event and stage == 0:
                    self.refined.set(True)
                mesh = mesh[:(0, len(previous[1]), len(mesh))[stage]]
                xyz = "; ".join(f"{x:.4g}" for x in q[0])
                message = f"Первая точка грани   ({xyz})"
            self.base, self.result = (p, faces), (q, mesh)
            count = f"Вершин — {len(q)}     •     "
            count += (f"Граней — {len(mesh)}" if self.mode
                      else f"Звеньев — {len(q)-1}")
            self.stats.configure(text=count)
            if self.mode:
                message += "      •      Вращение мышью"
            self.info.configure(text=message, wraplength=500)
        except ValueError as error:
            self.stats.configure(text="Проверьте исходные данные")
            self.info.configure(text=str(error), wraplength=480)
        self.draw()

    def start(self, event):
        self.anchor = np.array([event.x, event.y])

    def rotate(self, event):
        if self.mode:
            self.angle += (np.array([event.x, event.y])-self.anchor)*0.45
            self.start(event)
            self.draw()

    def draw(self, event=None):
        c = self.canvas
        c.delete("all")
        if self.result is None:
            return
        (p, faces), (q, mesh) = self.base, self.result
        a, b = np.radians(self.angle)
        ca, cb, sa, sb = np.cos(a), np.cos(b), np.sin(a), np.sin(b)
        matrix = [[ca, -sa*sb, sa*cb], [-sa, -ca*sb, ca*cb], [0, -cb, -sb]]
        xyz = np.vstack((p, q)) @ matrix
        xy = xyz[:, :2]
        size = np.array([c.winfo_width(), c.winfo_height()])
        scale = np.min(np.maximum(size-75, 1) /
                       np.maximum(np.ptp(xy, axis=0), 1e-12))
        xy[:] = size/2 + scale*(xy - (xy.min(0)+xy.max(0))/2)
        old, new = xy[:len(p)], xy[len(p):]
        if self.mode and mesh:
            depths = xyz[len(p):, 2]
            order = np.argsort([depths[f].mean() for f in mesh])[::-1]
            i, j, k = np.array([(f[0], f[1], f[-1]) for f in mesh]).T
            normals = np.cross(q[j]-q[i], q[k]-q[i])
            norm = np.maximum(np.linalg.norm(normals, axis=1), 1e-30)
            light = np.abs(normals @ np.array(matrix)[:, 2]) / norm
            colors = (light[:, None]*[135, 106, 68] + [58, 129, 162]).astype(int)
            for idx in order:
                color = "#%02x%02x%02x" % tuple(colors[idx])
                c.create_polygon(*new[mesh[idx]].ravel(), fill=color, outline=INK)
        elif not self.mode:
            c.create_line(*new.ravel(), fill=TEAL, width=3)
        if self.original.get():
            for f in faces or [list(range(len(p)))]:
                ids = f+[f[0]] if faces else f
                c.create_line(*old[ids].ravel(), fill=GUIDE, dash=(5, 4), width=1)
        for active, points, r, color in ((self.refined, new, 3, TEAL),
                                         (self.original, old, 5, GUIDE)):
            if active.get():
                for x, y in points:
                    c.create_oval(x-r, y-r, x+r, y+r, fill=color, outline=WHITE)

    def export(self):
        self.calculate()
        if self.result is None:
            return
        path = filedialog.asksaveasfilename(defaultextension=".obj",
                                            filetypes=[("Wavefront OBJ", "*.obj")])
        if path:
            try:
                save_obj(path, *self.result, curve=self.mode == 0)
                self.info.configure(text=f"Записан файл {Path(path).name}")
            except OSError as error:
                messagebox.showerror("Ошибка записи", str(error))


if __name__ == "__main__":
    Application().mainloop()
