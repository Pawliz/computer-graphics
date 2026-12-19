"""Лабораторная № 14. Запуск из PyCharm или командой python main.py."""
import os
import sys
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

from PIL import ImageDraw, ImageTk
from processing import COLORS, SHAPES, Warnock, depth, inside, save_obj

# Относительные пути к библиотекам Tcl/Tk для Windows с кириллицей в пути.
if sys.platform == 'win32':
    for key, name in [('TCL_LIBRARY', 'tcl8.6'), ('TK_LIBRARY', 'tk8.6')]:
        lib = Path(sys.base_prefix) / 'tcl' / name
        if lib.is_dir() and lib.drive == Path.cwd().drive:
            os.environ.setdefault(key, os.path.relpath(lib))

BG, INK, TEAL = '#EDF2F6', '#162F49', '#096766'
FONT, BOLD = ('Segoe UI', -15), ('Segoe UI', -16, 'bold')


class Application(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title(
            'Лабораторная № 14 — Удаление невидимых поверхностей · Вариант 8')
        self.geometry('1080x680')
        self.minsize(1070, 670)
        self.configure(bg=BG)
        self.grid_on = tk.BooleanVar(value=True)
        self.axes_on = tk.BooleanVar(value=True)
        self.params = []
        self.build()
        self.apply()

    def build(self):
        style = ttk.Style(self)
        style.theme_use('clam')
        style.configure('.', background=BG, foreground=INK, font=FONT)
        style.configure('TButton', background='white', padding=(8, 5))
        style.configure('Go.TButton', background=TEAL, foreground='white')
        style.map('Go.TButton', background=[('active', '#084D50')])
        bar = ttk.Frame(self, padding=(16, 12))
        bar.pack(fill='x')
        ttk.Label(bar, text='Алгоритм Варнока',
                  font=('Segoe UI', -24, 'bold')).pack(
            side='left', padx=(0, 28))
        for label, jump in [('В начало', -50), ('Назад', -1),
                            ('Шаг +', 1), ('Итог', 50)]:
            ttk.Button(bar, text=label, width=9,
                       command=lambda j=jump: self.step(j),
                       style='Go.TButton' if jump == 1 else 'TButton').pack(
                side='left', padx=3)
        self.counter = ttk.Label(bar, font=BOLD)
        self.counter.pack(side='left', padx=15)
        ttk.Button(bar, text='Сохранить OBJ…', command=self.export).pack(
            side='right')

        footer = ttk.Frame(self, padding=(16, 12))
        footer.pack(side='bottom', fill='x')
        for label, lo, hi, value in [('Ширина', 200, 720, 640),
                                     ('Высота', 150, 540, 480),
                                    ('Масштаб, %', 40, 250, 100)]:
            ttk.Label(footer, text=label).pack(side='left')
            entry = ttk.Spinbox(footer, from_=lo, to=hi,
                                increment=10, width=5, font=FONT)
            entry.set(value)
            entry.pack(side='left', padx=(6, 14))
            entry.bind('<Return>', self.apply)
            self.params.append((entry, lo, hi))
        ttk.Button(footer, text='Применить', command=self.apply).pack(side='left')
        for text, var in [('Сетка', self.grid_on), ('Оси', self.axes_on)]:
            ttk.Checkbutton(footer, text=text, variable=var,
                            command=self.draw).pack(
                side='right', padx=12)

        panel = ttk.Frame(self, padding=(18, 9), width=302, style='Side.TFrame')
        style.configure('Side.TFrame', background='white')
        panel.pack(side='right', fill='y', padx=(12, 14))
        panel.pack_propagate(False)

        def line(text='', font=FONT, color=INK, pady=3):
            part = ttk.Label(panel, text=text, font=font, foreground=color,
                             wraplength=265, background='white')
            part.pack(fill='x', pady=pady)
            return part

        line('Выбранное окно', ('Segoe UI', -20, 'bold'))
        self.box_text = line()
        self.result = line(font=BOLD, color=TEAL, pady=7)
        ttk.Separator(panel).pack(fill='x', pady=6)
        line('Положение относительно окна', BOLD)
        self.rows = []
        for i, color in enumerate(COLORS, 1):
            row = ttk.Frame(panel, style='Side.TFrame')
            row.pack(fill='x', pady=3)
            tk.Label(row, text=f'П{i}', font=BOLD, width=4, bg=color,
                     fg=INK if i == 3 else 'white').pack(side='left')
            state = ttk.Label(row, background='white')
            state.pack(side='left', padx=10)
            z = ttk.Label(row, background='white')
            z.pack(side='right')
            self.rows.append((state, z))
        line('Глубина z дана в центре окна. Чем больше z, тем ближе грань.',
             color='#47637C', pady=6)
        ttk.Separator(panel).pack(fill='x', pady=6)
        self.stats = line(font=BOLD)
        self.hint = line(color='#47637C')
        self.canvas = tk.Canvas(self, bg='#DCE5EC', highlightthickness=0)
        self.canvas.pack(fill='both', expand=True, padx=(14, 0))
        self.canvas.bind('<Configure>', self.draw)
        self.canvas.bind('<Button-1>', self.select)

    def apply(self, event=None):
        for entry, lo, hi in self.params:
            s = entry.get().strip()
            if not s.isdecimal() or len(s) > 4 or not lo <= int(s) <= hi:
                messagebox.showwarning('Размеры',
                                       f'Введите целое число от {lo} до {hi}.')
                entry.focus_set()
                return
        w, h, zoom = [int(e.get()) for e, _, _ in self.params]
        self.model = Warnock(w, h, zoom)
        self.point = (int(.466 * w), int(.447 * h))
        self.level = 0
        self.step(50)

    def step(self, jump):
        last = len(self.model.levels) - 1
        self.level = max(0, min(self.level + jump, last))
        self.counter.configure(text=f'Уровень {self.level} из {last}')
        self.final = self.level == last
        m = self.model
        image = m.render(self.level, borders=not self.final)
        if not self.final:
            draw = ImageDraw.Draw(image)
            for poly, color in zip(SHAPES, COLORS):
                points = [(m.width / 2 + a*m.scale, m.height / 2 - b*m.scale)
                          for a, b in poly]
                draw.polygon(points, outline=color, width=2)
        self.photo = ImageTk.PhotoImage(image)
        nodes = self.model.levels[self.level]
        n = sum(p.action == 'Деление' for p in nodes)
        total = sum(len(row) for row in self.model.levels[:self.level + 1])
        self.stats.configure(text=f'Проверено окон: {total}\nТребуют деления: {n}')
        self.hint.configure(text='Щелчок по сцене выбирает окно.\n'
                            + ('«В начало» покажет контуры.' if self.final else
                               'Серо-голубые окна делятся.'))
        self.draw()

    def draw(self, event=None):
        c, m = self.canvas, self.model
        c.delete('all')
        # Центрируем растр. Один пиксель окна соответствует одному пикселю холста.
        self.x0 = (c.winfo_width() - m.width) // 2
        self.y0 = (c.winfo_height() - m.height) // 2
        x, y = self.x0, self.y0
        u, v = x + m.width, y + m.height
        cx, cy = x + m.width / 2, y + m.height / 2
        c.create_image(x, y, image=self.photo, anchor='nw')
        if self.grid_on.get():
            for center, size, vertical in [(cx, m.width, True),
                                           (cy, m.height, False)]:
                limit = int(size / (2 * m.scale))
                for j in range(-limit, limit + 1):
                    pos = center + j * m.scale
                    line = (pos, y, pos, v) if vertical else (x, pos, u, pos)
                    c.create_line(*line, fill='#94ADBF', dash=(1, 4))
                    if j and abs(j) * m.scale < size / 2 - 15 and m.scale >= 20:
                        px, py = (pos, v - 13) if vertical else (x + 14, pos)
                        c.create_text(px, py, text=j if vertical else -j,
                                      fill='#455E72')
        if self.axes_on.get():
            for a, b, d, e, label in [(x, cy, u-4, cy, 'X'),
                                      (cx, v, cx, y+4, 'Y')]:
                c.create_line(a, b, d, e, fill=INK, arrow='last')
                c.create_text(d-13, e+13, text=label, fill=INK, font=BOLD)
            c.create_text(cx-10, cy+10, text='0', fill=INK)
        self.inspect()

    def select(self, event):
        x, y = event.x - self.x0, event.y - self.y0
        if 0 <= x < self.model.width and 0 <= y < self.model.height:
            self.point = (x, y)
            self.inspect()

    def inspect(self):
        k, node = self.model.locate(self.level, *self.point)
        a, b, u, v = node.box
        self.canvas.delete('selection')
        for color, width in [(INK, 4), ('#FFE56A', 2)]:
            self.canvas.create_rectangle(
                self.x0+a, self.y0+b, self.x0+u, self.y0+v,
                outline=color, width=width, tags='selection')
        self.box_text.configure(text=f'Уровень {k}   ·   {u-a} × {v-b} пикс.\n'
                                f'X от {a} до {u-1}     Y от {b} до {v-1}')
        face = f' · П{node.face+1}' if node.face >= 0 else ''
        self.result.configure(text=node.action + face)
        left, low, right, high = self.model.world(node.box)
        x, y = (left + right) / 2, (low + high) / 2
        for i, (state, label) in enumerate(self.rows):
            state.configure(text=node.relations[i])
            value = f'z = {depth(i, x, y):.3f}' if inside(i, x, y) else '—'
            label.configure(text=value.replace('.', ','))

    def export(self):
        path = filedialog.asksaveasfilename(defaultextension='.obj',
                                            filetypes=[('Wavefront OBJ', '*.obj')],
                                            initialfile='warnock.obj')
        if path:
            try:
                save_obj(path)
                self.hint.configure(text='Сохранено в OBJ: 22 вершины, 5 граней.')
            except OSError as exc:
                messagebox.showerror('Ошибка записи', str(exc))


if __name__ == '__main__':
    Application().mainloop()
