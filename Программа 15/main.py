"""Лабораторная работа №15. Обмен геометрией в формате OBJ."""
import os
import sys
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

import numpy as np

from PIL import Image, ImageColor, ImageTk
from processing import icosahedron, project, raster, read_obj, records, save_obj

EXAMPLES = Path(__file__).with_name("examples")
MODELS = {
    "№11    Икосаэдр": None,
    "№12    Поверхность Безье": "Bezier",
    "№12    Поверхность Ду–Сабина": "DooSabin",
    "№14    Пять многоугольников": "Warnock",
}
INK, BG, ACCENT = "#19324a", "#f0f4f8", "#006e77"
PALETTE = ("#518be0", "#26ac9a", "#f2ae3d", "#ec7366", "#9864cb")

# Относительные пути для установки Tcl/Tk в каталоге с кириллицей.
if sys.platform == "win32":
    for key, name in (("TCL_LIBRARY", "tcl8.6"), ("TK_LIBRARY", "tk8.6")):
        lib = Path(sys.base_prefix) / "tcl" / name
        if lib.is_dir() and lib.drive == Path.cwd().drive:
            os.environ.setdefault(key, os.path.relpath(lib))


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Лабораторная работа №15   •   Формат Wavefront OBJ")
        self.geometry("1040x660")
        self.minsize(830, 565)
        self.configure(bg=BG)
        self.option_add("*Font", ("Segoe UI", 10))
        self.model = tk.StringVar(value=next(iter(MODELS)))
        self.mode = tk.StringVar(value="Ортогональная")
        self.factor = tk.StringVar(value="1")
        self.frame_only = tk.BooleanVar()
        self.status = tk.StringVar()
        top = tk.Frame(self, bg=BG)
        top.pack(fill="x", padx=18, pady=14)
        tk.Label(top, text="Экспорт в OBJ", font=("Segoe UI", 17, "bold"),
                 fg=INK, bg=BG).pack(side="left")
        tk.Button(top, text="Сохранить OBJ…", fg="white", bg=ACCENT, bd=0,
                  padx=16, pady=7, command=self.save).pack(side="right")
        ttk.Button(top, text="Открыть OBJ…", command=self.open_file).pack(
            side="right", padx=12)
        tk.Label(self, textvariable=self.status, fg=ACCENT, bg=BG,
                 anchor="w").pack(side="bottom", fill="x", padx=18, pady=10)
        right = tk.Frame(self, bg=BG)
        right.pack(side="right", fill="y", padx=18)

        def label(text):
            tk.Label(right, text=text, fg=INK, bg=BG,
                     font=("Segoe UI", 10, "bold")).pack(anchor="w", pady=(5, 4))

        def choice(var, items, action):
            box = ttk.Combobox(right, width=32, state="readonly",
                               textvariable=var, values=tuple(items))
            box.bind("<<ComboboxSelected>>", lambda _: action())
            box.pack(fill="x", pady=(0, 7))

        label("Исходная модель")
        choice(self.model, MODELS, self.example)
        label("Проекция")
        choice(self.mode, ("Ортогональная", "Центральная"), self.draw)
        tk.Checkbutton(right, text="Только каркас", variable=self.frame_only,
                       bg=BG, fg=INK, command=self.draw).pack(anchor="w")
        label("Множитель координат в файле")
        choice(self.factor, ("0.1", "0.5", "1", "2", "10"), self.preview)
        label("Содержимое OBJ")
        self.text = tk.Text(right, width=34, height=8, font=("Consolas", 10),
                            fg=INK, bg="white", bd=0, padx=10, pady=9, wrap="none")
        xs = ttk.Scrollbar(right, orient="horizontal", command=self.text.xview)
        ys = ttk.Scrollbar(right, command=self.text.yview)
        self.text.configure(xscrollcommand=xs.set, yscrollcommand=ys.set)
        xs.pack(side="bottom", fill="x")
        ys.pack(side="right", fill="y")
        self.text.pack(fill="both", expand=True)
        self.canvas = tk.Canvas(self, bg="white", highlightthickness=0)
        self.canvas.pack(fill="both", expand=True, padx=(18, 0))
        self.canvas.bind("<Configure>", self.draw)
        self.canvas.bind("<Button-1>", self.press)
        self.canvas.bind("<B1-Motion>", self.drag)
        self.canvas.bind("<Double-1>", self.reset)
        self.example()

    def example(self):
        source = MODELS[self.model.get()]
        self.mesh = read_obj(
            EXAMPLES / (source + ".obj")) if source else icosahedron()
        self.set_mesh()

    def set_mesh(self):
        self.factor.set("1")
        self.reset()
        self.preview()

    def reset(self, event=None):
        self.azimuth, self.elevation = 32, 27
        if self.mesh.name == "Warnock":
            self.azimuth, self.elevation = 0, 90
        self.draw()

    def press(self, event):
        self.start = event.x, event.y, self.azimuth, self.elevation

    def drag(self, event):
        x, y, a, e = self.start
        self.azimuth = a + (event.x - x) / 2
        self.elevation = e + (event.y - y) / 2
        self.draw()

    def draw(self, event=None):
        c, m = self.canvas, self.mesh
        w, h = c.winfo_width(), c.winfo_height()
        c.delete("all")
        p = project(m.vertices, self.azimuth, self.elevation,
                    self.mode.get() == "Центральная")
        xy = p[:, :2] * (0.413 * min(w, h)) + [w/2, h/2]
        colors = []
        for i, face in enumerate(m.faces):
            ids = list(face)
            if self.frame_only.get():
                c.create_polygon(*xy[ids].ravel(), fill="", outline=INK, width=1.5)
                continue
            a, b, d = p[ids[:3]]
            n = np.cross(b-a, d-a)
            t = abs(n @ [0.35, -0.5, 0.79]) / (np.linalg.norm(n) or 1)
            fill = int(37+119*t), int(122+99*t), int(166+70*t)
            if m.name == "Warnock":
                fill = ImageColor.getrgb(PALETTE[i % len(PALETTE)])
            colors.append(fill)
        if colors:
            rgb = raster(xy, p[:, 2], m.faces, colors, w, h)
            self.image = ImageTk.PhotoImage(Image.fromarray(rgb))
            c.create_image(0, 0, image=self.image, anchor="nw")
        for line in m.lines:
            c.create_line(*xy[list(line)].ravel(), fill=ACCENT, width=3)
        if not m.faces or self.frame_only.get():
            for x, y in xy:
                c.create_oval(x-3, y-3, x+3, y+3, fill="#ec7541", outline="white")
        stats = (f"Вершин  {len(p)}      Граней  {len(m.faces)}"
                 f"      Линий  {len(m.lines)}")
        c.create_text(18, 18, anchor="nw", text=stats, fill=INK,
                      font=("Segoe UI", 11, "bold"))
        c.create_text(18, h-14, anchor="sw", fill="#50657b",
                      text="Поворот мышью    •    "
                           "Двойной щелчок возвращает исходный вид")

    def output(self):
        return self.mesh.scaled(float(self.factor.get()))

    def preview(self):
        self.text.configure(state="normal")
        self.text.delete("1.0", "end")
        self.text.insert("1.0", "\n".join(records(self.output())))
        self.text.configure(state="disabled")
        self.status.set("Поворот и проекция меняют только вид. "
                        "В OBJ сохраняются 3D-координаты.")

    def open_file(self):
        path = filedialog.askopenfilename(filetypes=[("Wavefront OBJ", "*.obj")])
        if path:
            try:
                self.mesh = read_obj(path)
                self.model.set(Path(path).name)
                self.set_mesh()
            except (OSError, ValueError) as error:
                messagebox.showerror("Не удалось открыть OBJ", str(error))

    def save(self):
        path = filedialog.asksaveasfilename(defaultextension=".obj",
                filetypes=[("Wavefront OBJ", "*.obj")],
                initialfile=self.mesh.name + ".obj")
        if path:
            try:
                save_obj(path, self.output())
                self.status.set(f"{Path(path).name}   •   Файл прочитан повторно. "
                                "Координаты и индексы совпали.")
            except (OSError, ValueError) as error:
                messagebox.showerror("Не удалось сохранить OBJ", str(error))


if __name__ == "__main__":
    App().mainloop()
