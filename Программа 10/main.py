#!/usr/bin/env python3
# Лабораторная работа №10, вариант 8
# Кривая Чайкина, поверхность Безье и уточнение сетки Ду — Сабина.
# Python 3, стандартная библиотека (Tkinter).

import tkinter as tk
from tkinter import ttk, messagebox
import math

Vec = tuple[float, float, float]

def add(a, b): return (a[0]+b[0], a[1]+b[1], a[2]+b[2])
def mul(a, k): return (a[0]*k, a[1]*k, a[2]*k)
def avg(points):
    n = len(points)
    return tuple(sum(p[d] for p in points)/n for d in range(3))

def chaikin(points, closed=False):
    """Один шаг алгоритма Чайкина (углы 1/4 и 3/4)."""
    if len(points) < 2:
        return points[:]
    result = []
    count = len(points) if closed else len(points)-1
    for i in range(count):
        p, q = points[i], points[(i+1) % len(points)]
        result.extend([add(mul(p, .75), mul(q, .25)),
                       add(mul(p, .25), mul(q, .75))])
    if not closed:
        result = [points[0]] + result + [points[-1]]
    return result

def bernstein(i, n, t):
    return math.comb(n, i) * (t**i) * ((1-t)**(n-i))

def bezier_surface(grid, steps=12):
    """Сэмплирование поверхности Безье по прямоугольной сетке контрольных точек."""
    m, n = len(grid), len(grid[0])
    samples = []
    for iu in range(steps+1):
        u = iu/steps
        row = []
        bu = [bernstein(i, m-1, u) for i in range(m)]
        for iv in range(steps+1):
            v = iv/steps
            bv = [bernstein(j, n-1, v) for j in range(n)]
            p = [0.0, 0.0, 0.0]
            for i in range(m):
                for j in range(n):
                    w = bu[i]*bv[j]
                    for d in range(3):
                        p[d] += w*grid[i][j][d]
            row.append(tuple(p))
        samples.append(row)
    return samples

def doo_sabin_once(vertices, faces):
    """
    Один шаг Ду—Сабина для ориентированной полигональной сетки.
    Создаются грани исходных граней, рёбер и вершин.
    Вход: список 3D вершин и список граней (индексы вершин).
    """
    corner = {}  # (face_index, local_corner) -> new point
    for fi, face in enumerate(faces):
        n = len(face)
        if n < 3: continue
        pts = [vertices[k] for k in face]
        for i in range(n):
            q = [0.0, 0.0, 0.0]
            for j in range(n):
                angle = 2*math.pi*(i-j)/n
                w = (1 + 2*math.cos(angle) +
                     (2*math.cos(2*angle) if n > 2 else 0)) / n
                for d in range(3):
                    q[d] += w*pts[j][d]
            corner[(fi, i)] = tuple(q)

    new_vertices = []
    new_faces = []
    index = {}
    def add_point(key, point):
        if key not in index:
            index[key] = len(new_vertices)
            new_vertices.append(point)
        return index[key]

    # Face faces: one inset polygon for every original face.
    for fi, face in enumerate(faces):
        ids = [add_point((fi, i), corner[(fi, i)]) for i in range(len(face))]
        if len(ids) >= 3: new_faces.append(ids)

    # Edge faces: a quad for each edge shared by two faces.
    edge_uses = {}
    for fi, face in enumerate(faces):
        for i, a in enumerate(face):
            b = face[(i+1) % len(face)]
            key = tuple(sorted((a, b)))
            edge_uses.setdefault(key, []).append((fi, i, (i+1) % len(face)))
    for uses in edge_uses.values():
        if len(uses) == 2:
            f1, i1, j1 = uses[0]
            f2, i2, j2 = uses[1]
            ids = [index[(f1, i1)], index[(f1, j1)],
                   index[(f2, j2)], index[(f2, i2)]]
            new_faces.append(ids)

    # Vertex faces: order incident corner points around each original vertex.
    for vi, v in enumerate(vertices):
        incident = []
        for fi, face in enumerate(faces):
            if vi in face:
                local = face.index(vi)
                p = corner[(fi, local)]
                incident.append((math.atan2(p[1]-v[1], p[0]-v[0]), index[(fi, local)]))
        if len(incident) >= 3:
            incident.sort(key=lambda x: x[0])
            ids = [x[1] for x in incident]
            # Avoid degenerate duplicate indices.
            if len(set(ids)) >= 3:
                new_faces.append(ids)
    return new_vertices, new_faces

def parse_points(text):
    pts = []
    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith("#"): continue
        vals = [float(x) for x in line.replace(",", " ").split()]
        if len(vals) == 2: vals.append(0.0)
        if len(vals) != 3: raise ValueError("В каждой строке нужно указать x y или x y z.")
        pts.append(tuple(vals))
    return pts

def project(p, width, height, scale=1.0):
    # Простая изометрическая проекция.
    x, y, z = p
    sx = (x - 0.45*z) * scale
    sy = (y - 0.35*z) * scale
    return width/2 + sx, height/2 - sy

class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Лабораторная работа №10 — вариант 8")
        self.geometry("1120x760")
        self.minsize(850, 600)
        self.mode = tk.StringVar(value="chaikin")
        self.iterations = tk.IntVar(value=3)
        self.show_control = tk.BooleanVar(value=True)
        self.show_refined = tk.BooleanVar(value=True)
        self.status = tk.StringVar(value="Выберите метод и нажмите «Построить».")

        top = ttk.Frame(self, padding=8)
        top.pack(fill="x")
        ttk.Label(top, text="Метод:").pack(side="left")
        for value, label in [("chaikin", "Кривая Чайкина"),
                             ("bezier", "Поверхность Безье"),
                             ("doo", "Ду — Сабин")]:
            ttk.Radiobutton(top, text=label, variable=self.mode, value=value,
                            command=self.load_example).pack(side="left", padx=8)
        ttk.Label(top, text="Итерации / разбиения:").pack(side="left", padx=(18, 4))
        ttk.Spinbox(top, from_=1, to=6, width=4, textvariable=self.iterations).pack(side="left")
        ttk.Checkbutton(top, text="Исходные контрольные точки", variable=self.show_control,
                        command=self.draw).pack(side="left", padx=12)
        ttk.Checkbutton(top, text="Уточнённые точки", variable=self.show_refined,
                        command=self.draw).pack(side="left")

        body = ttk.Panedwindow(self, orient="horizontal")
        body.pack(fill="both", expand=True, padx=8, pady=4)
        left = ttk.Frame(body, padding=6)
        right = ttk.Frame(body, padding=4)
        body.add(left, weight=1); body.add(right, weight=3)
        ttk.Label(left, text="Исходные данные", font=("TkDefaultFont", 11, "bold")).pack(anchor="w")
        ttk.Label(left, text="Кривая: по одной точке x y на строку.\n"
                             "Безье: сетка 4×4 (16 точек), строки по y.\n"
                             "Ду—Сабин: формат вершин и граней ниже.",
                  justify="left", wraplength=300).pack(anchor="w", pady=5)
        self.editor = tk.Text(left, width=38, height=25, font=("TkFixedFont", 10), undo=True)
        self.editor.pack(fill="both", expand=True)
        buttons = ttk.Frame(left); buttons.pack(fill="x", pady=6)
        ttk.Button(buttons, text="Построить", command=self.build).pack(side="left")
        ttk.Button(buttons, text="Вернуть пример", command=self.load_example).pack(side="left", padx=5)
        ttk.Button(buttons, text="Очистить", command=lambda: self.canvas.delete("all")).pack(side="left")
        self.canvas = tk.Canvas(right, bg="white", highlightthickness=1, highlightbackground="#aaa")
        self.canvas.pack(fill="both", expand=True)
        ttk.Label(self, textvariable=self.status, relief="sunken", anchor="w", padding=5).pack(fill="x")
        self.load_example()

    def load_example(self):
        # При смене режима/загрузке примера не оставляем результат прошлого метода.
        self.result = None
        if hasattr(self, "canvas"):
            self.canvas.delete("all")
        mode = self.mode.get()
        if mode == "chaikin":
            data = "100 120\n180 330\n300 100\n430 320\n560 130\n680 300"
            hint = "Пример: открытая ломаная из 6 точек."
        elif mode == "bezier":
            rows = []
            for j in range(4):
                rows.append("   ".join(f"{i*150} {j*130} {((i+j)%2)*100}" for i in range(4)))
            data = "\n".join(rows)
            hint = "Сетка 4×4: каждая строка — ряд из четырёх точек x y z."
        else:
            data = ("# Вершины: x y z (нумерация с 0)\n"
                    "0 0 0\n160 0 0\n160 160 0\n0 160 0\n"
                    "0 0 140\n160 0 140\n160 160 140\n0 160 140\n"
                    "# Грани: индексы вершин по кругу\n"
                    "0 3 2 1\n4 5 6 7\n0 1 5 4\n1 2 6 5\n2 3 7 6\n3 0 4 7")
            hint = "Замкнутая полигональная сетка куба (6 четырёхугольных граней)."
        self.editor.delete("1.0", "end"); self.editor.insert("1.0", data)
        self.status.set(hint)
        self.draw()

    def build(self):
        try:
            mode = self.mode.get()
            iterations = max(1, min(6, int(self.iterations.get())))
            if mode == "chaikin":
                points = parse_points(self.editor.get("1.0", "end"))
                if len(points) < 2: raise ValueError("Для кривой нужно не менее двух точек.")
                levels = [points]
                for _ in range(iterations): levels.append(chaikin(levels[-1]))
                self.result = ("curve", levels)
                self.status.set(f"Чайкин: {len(points)} исходных точек, {len(levels[-1])} точек после {iterations} итераций.")
            elif mode == "bezier":
                lines = [ln for ln in self.editor.get("1.0", "end").splitlines()
                         if ln.strip() and not ln.strip().startswith("#")]
                # В каждой строке записано несколько точек подряд.
                # Для сетки 4x4 из 3D-точек: 12 чисел в строке (4 тройки).
                # Для 2D-точек: 8 чисел в строке (4 пары).
                raw_rows = []
                for ln in lines:
                    values = [float(x) for x in ln.replace(",", " ").split()]
                    if not values:
                        continue
                    raw_rows.append(values)
                if not raw_rows:
                    raise ValueError("Введите контрольную сетку поверхности Безье.")
                widths = {len(row) for row in raw_rows}
                if len(widths) != 1:
                    raise ValueError("Во всех строках сетки должно быть одинаковое число координат.")
                width = len(raw_rows[0])
                if width % 3 == 0:
                    stride = 3
                elif width % 2 == 0:
                    stride = 2
                else:
                    raise ValueError("В строке должно быть 2 или 3 координаты на каждую точку.")
                grid = []
                for values in raw_rows:
                    row = []
                    for k in range(0, len(values), stride):
                        xyz = values[k:k+stride]
                        if stride == 2:
                            xyz.append(0.0)
                        row.append(tuple(xyz))
                    grid.append(row)
                if len(grid) < 2 or len({len(r) for r in grid}) != 1 or len(grid[0]) < 2:
                    raise ValueError("Для поверхности Безье нужна прямоугольная сетка минимум 2×2.")
                samples = bezier_surface(grid, steps=4*iterations+8)
                self.result = ("surface", grid, samples)
                self.status.set(f"Безье: сетка {len(grid)}×{len(grid[0])}, построено {(len(samples))**2} точек поверхности.")
            else:
                lines = self.editor.get("1.0", "end").splitlines()
                split = next((i for i, ln in enumerate(lines) if "Грани" in ln), None)
                if split is None: raise ValueError("Добавьте строку-комментарий '# Грани', затем список граней.")
                vertices = parse_points("\n".join(lines[:split]))
                faces = []
                for ln in lines[split+1:]:
                    ln = ln.strip()
                    if not ln or ln.startswith("#"): continue
                    face = [int(x) for x in ln.replace(",", " ").split()]
                    if len(face) < 3 or any(k < 0 or k >= len(vertices) for k in face):
                        raise ValueError("Некорректная грань: проверьте индексы вершин.")
                    faces.append(face)
                if not faces: raise ValueError("Не задано ни одной грани.")
                levels = [(vertices, faces)]
                for _ in range(iterations):
                    nv, nf = doo_sabin_once(*levels[-1])
                    if not nf: raise ValueError("Не удалось выполнить уточнение сетки. Проверьте топологию.")
                    levels.append((nv, nf))
                self.result = ("doo", levels)
                self.status.set(f"Ду—Сабин: {len(vertices)} исходных вершин, {len(faces)} граней; после уточнения — {len(levels[-1][0])} вершин, {len(levels[-1][1])} граней.")
            self.draw()
        except Exception as e:
            messagebox.showerror("Ошибка входных данных", str(e))

    def draw_polyline(self, pts, color, width=2, close=False):
        if len(pts) < 2: return
        coords = []
        for p in pts:
            x, y = project(p, max(1, self.canvas.winfo_width()), max(1, self.canvas.winfo_height()), .75)
            coords.extend((x, y))
        if close: coords.extend(coords[:2])
        self.canvas.create_line(*coords, fill=color, width=width, smooth=False)

    def draw(self):
        if not hasattr(self, "canvas"): return
        self.canvas.delete("all")
        if not hasattr(self, "result") or self.result is None:
            return
        w, h = max(1, self.canvas.winfo_width()), max(1, self.canvas.winfo_height())
        kind = self.result[0]
        if kind == "curve":
            levels = self.result[1]
            self.draw_polyline(levels[0], "#888", 1)
            if self.show_control.get():
                for p in levels[0]:
                    x,y=project(p,w,h,.75); self.canvas.create_oval(x-4,y-4,x+4,y+4,fill="#2563eb",outline="")
            if self.show_refined.get():
                self.draw_polyline(levels[-1], "#dc2626", 3)
                for p in levels[-1][::max(1,len(levels[-1])//70)]:
                    x,y=project(p,w,h,.75); self.canvas.create_oval(x-2,y-2,x+2,y+2,fill="#dc2626",outline="")
            self.canvas.create_text(12,12,anchor="nw",text="Синий — исходные точки; красный — кривая Чайкина",fill="#333")
        elif kind == "surface":
            grid, samples = self.result[1], self.result[2]
            # Контрольная сетка
            if self.show_control.get():
                for row in grid: self.draw_polyline(row, "#2563eb", 1)
                for j in range(len(grid[0])):
                    self.draw_polyline([row[j] for row in grid], "#2563eb", 1)
                for row in grid:
                    for p in row:
                        x,y=project(p,w,h,.65); self.canvas.create_oval(x-3,y-3,x+3,y+3,fill="#2563eb",outline="")
            if self.show_refined.get():
                for row in samples: self.draw_polyline(row, "#dc2626", 1)
                for j in range(len(samples[0])):
                    self.draw_polyline([row[j] for row in samples], "#dc2626", 1)
            self.canvas.create_text(12,12,anchor="nw",text="Синяя — контрольная сетка; красная — поверхность Безье",fill="#333")
        else:
            levels = self.result[1]
            # Отображаем исходную и итоговую полигональные сетки.
            if self.show_control.get(): self.draw_mesh(*levels[0], color="#2563eb")
            if self.show_refined.get(): self.draw_mesh(*levels[-1], color="#dc2626")
            self.canvas.create_text(12,12,anchor="nw",text="Синяя — исходная сетка; красная — уточнённая сетка Ду—Сабина",fill="#333")

    def draw_mesh(self, vertices, faces, color):
        seen = set()
        for face in faces:
            for i,a in enumerate(face):
                b=face[(i+1)%len(face)]
                key=tuple(sorted((a,b)))
                if key in seen: continue
                seen.add(key)
                self.draw_polyline([vertices[a],vertices[b]], color, 1)
        for p in vertices:
            x,y=project(p,max(1,self.canvas.winfo_width()),max(1,self.canvas.winfo_height()),.75)
            self.canvas.create_oval(x-2,y-2,x+2,y+2,fill=color,outline="")

if __name__ == "__main__":
    App().mainloop()
