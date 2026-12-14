"""Введение в фильтрацию изображений. Запуск через python main.py."""
import os
import sys
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

from PIL import Image, ImageTk
from processing import apply_filter, load_image, save_image

EXAMPLE = Path(__file__).parent / "examples" / "source.png"
MODES = ("source", "low", "high")
TITLES = ("Исходное изображение", "1. ФНЧ · Усреднение 3×3",
          "2. ФВЧ · Лапласиан гауссиана 5×5")
START = "Откройте изображение или нажмите «Пример»."

# Tcl в Windows может неверно прочитать путь с кириллицей.
if sys.platform == "win32":
    for key, name in (("TCL_LIBRARY", "tcl8.6"), ("TK_LIBRARY", "tk8.6")):
        path = Path(sys.base_prefix) / "tcl" / name
        if path.is_dir() and path.drive == Path.cwd().drive:
            os.environ.setdefault(key, os.path.relpath(path))


class Application(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Лабораторная № 7 — Вариант 8")
        height = min(740, max(610, self.winfo_screenheight() - 105))
        self.geometry(f"1060x{height}")
        self.minsize(910, 610)
        self.configure(bg="#edf2f6")
        self.images, self.photos, self.canvases = {}, {}, {}
        self.filters, self.saves = {}, {}
        self.point = None
        self.status = tk.StringVar(value=START)
        self.build()
        self.reset()

    def build(self):
        style = ttk.Style(self)
        style.theme_use("clam")
        style.configure(".", font=("Segoe UI", 10), background="#edf2f6",
                        foreground="#172f47")
        style.configure("TButton", padding=(9, 5), background="#ffffff")
        style.configure("Filter.TButton", background="#106976",
                        foreground="white", font=("Segoe UI", 10, "bold"))
        style.map("Filter.TButton", background=[("disabled", "#dce5eb"),
                  ("active", "#0b515e")], foreground=[("disabled", "#607787")])
        head = ttk.Frame(self, padding=(16, 10))
        head.pack(fill="x")
        ttk.Label(head, text="Фильтрация изображений",
                  font=("Segoe UI", 18, "bold")).pack(side="left")
        for text, action in (("Сбросить", self.reset), ("Пример", self.demo),
                             ("Открыть…", self.open_file)):
            ttk.Button(head, text=text, command=action).pack(
                side="right", padx=(8, 0))

        area = ttk.Frame(self, padding=(10, 0))
        area.pack(expand=True, fill="both")
        area.columnconfigure((0, 1), weight=1, uniform="col")
        area.rowconfigure((0, 1), weight=1, uniform="row")
        for i, mode in enumerate(MODES):
            panel = ttk.Frame(area, padding=6)
            panel.grid(row=int(i > 0), column=int(i == 2), sticky="nsew")
            bar = ttk.Frame(panel)
            bar.pack(fill="x", pady=(0, 6))
            if i == 0:
                ttk.Label(bar, text=TITLES[i], padding=(0, 5),
                          font=("Segoe UI", 12, "bold")).pack(side="left")
                self.size_label = ttk.Label(bar)
                self.size_label.pack(side="right")
            else:
                button = ttk.Button(bar, text=TITLES[i], style="Filter.TButton",
                                    command=lambda m=mode: self.process(m))
                button.pack(side="left")
                self.filters[mode] = button
                save = ttk.Button(bar, text="Сохранить…",
                                  command=lambda m=mode: self.save(m))
                save.pack(side="right")
                self.saves[mode] = save
            canvas = tk.Canvas(panel, bg="#dce5eb", highlightthickness=0,
                               width=300, height=140, cursor="crosshair")
            canvas.pack(expand=True, fill="both")
            canvas.bind("<Configure>", lambda e, m=mode: self.draw(m))
            canvas.bind("<Button-1>", lambda e, m=mode: self.pick(e, m))
            self.canvases[mode] = canvas

        info = ttk.Frame(area, padding=(16, 10))
        info.grid(row=0, column=1, sticky="nsew")
        ttk.Label(info, text="Вариант 8   /   Каналы HSV",
                  font=("Segoe UI", 12, "bold")).pack(anchor="w")
        ttk.Label(info, text="Слева меняется яркость V, справа — насыщенность S."
                  ).pack(anchor="w", pady=(6, 12))
        self.coords = ttk.Label(info, font=("Segoe UI", 10, "bold"))
        self.coords.pack(anchor="w")
        self.values = ttk.Label(info, font=("Consolas", 11), justify="left")
        self.values.pack(anchor="w", pady=6)
        ttk.Label(info, text="Щёлкните по изображению для проверки пикселя."
                  ).pack(anchor="w")
        ttk.Label(self, textvariable=self.status, padding=(16, 6, 16, 10)
                  ).pack(fill="x", side="bottom")

    def reset(self):
        self.images.clear()
        self.photos.clear()
        self.point = None
        self.status.set(START)
        self.size_label.config(text="")
        for button in (*self.filters.values(), *self.saves.values()):
            button.config(state="disabled")
        for mode in MODES:
            self.draw(mode)
        self.inspect_pixel()

    def open_file(self):
        types = [("Изображения", "*.png *.bmp *.jpg *.jpeg *.tif *.tiff")]
        path = filedialog.askopenfilename(parent=self, filetypes=types)
        if path:
            self.load(Path(path))

    def demo(self):
        self.load(EXAMPLE)

    def load(self, path):
        try:
            source = load_image(path)
        except (OSError, ValueError, Image.DecompressionBombError) as error:
            messagebox.showerror("Ошибка чтения", str(error), parent=self)
            return
        self.reset()
        self.images["source"] = source
        self.size_label.config(text=f"{source.width} × {source.height} пикс.")
        self.draw("source")
        for button in self.filters.values():
            button.config(state="normal")
        self.status.set(f"Файл {path.name}. Выберите ФНЧ или ФВЧ.")

    def process(self, mode):
        self.status.set("Выполняется свёртка…")
        self.config(cursor="watch")
        self.update_idletasks()
        try:
            self.images[mode] = apply_filter(self.images["source"], mode)
        except (ValueError, MemoryError) as error:
            self.status.set("Не удалось обработать изображение.")
            messagebox.showerror("Ошибка фильтрации", str(error), parent=self)
            return
        finally:
            self.config(cursor="")
        self.draw(mode)
        self.saves[mode].config(state="normal")
        self.inspect_pixel()
        name = "ФНЧ" if mode == "low" else "ФВЧ"
        self.status.set(f"{name} применён к исходному изображению.")

    def save(self, mode):
        path = filedialog.asksaveasfilename(
            parent=self, initialfile=mode + ".png", defaultextension=".png",
            filetypes=[("PNG", "*.png"), ("BMP", "*.bmp")])
        if path:
            try:
                save_image(self.images[mode], path)
                self.status.set("Сохранено в файл " + Path(path).name)
            except (OSError, ValueError) as error:
                messagebox.showerror("Ошибка записи", str(error), parent=self)

    def draw(self, mode):
        canvas = self.canvases[mode]
        canvas.delete("all")
        w, h = canvas.winfo_width(), canvas.winfo_height()
        if mode not in self.images:
            tip = START if mode == "source" else "Результат фильтрации"
            canvas.create_text(w // 2, h // 2, text=tip, fill="#50697e",
                               font=("Segoe UI", 11))
            return
        image = self.images[mode].copy()
        image.thumbnail((max(1, w), max(1, h)), Image.Resampling.LANCZOS)
        self.photos[mode] = ImageTk.PhotoImage(image, master=self)
        canvas.create_image(w // 2, h // 2, image=self.photos[mode], tags="img")
        self.mark(mode)

    def mark(self, mode):
        canvas = self.canvases[mode]
        canvas.delete("mark")
        if self.point is None or mode not in self.images:
            return
        left, top, right, bottom = canvas.bbox("img")
        w, h = self.images[mode].size
        x = left + int((self.point[0] + 0.5) * (right - left) / w)
        y = top + int((self.point[1] + 0.5) * (bottom - top) / h)
        for r, color in [(8, "black"), (6, "white")]:
            canvas.create_oval(x-r, y-r, x+r, y+r, outline=color,
                               width=2, tags="mark")

    def pick(self, event, mode):
        if mode not in self.images:
            return
        left, top, right, bottom = self.canvases[mode].bbox("img")
        if left <= event.x < right and top <= event.y < bottom:
            w, h = self.images[mode].size
            self.point = (int((event.x - left + 0.5) * w / (right - left)),
                          int((event.y - top + 0.5) * h / (bottom - top)))
            for key in MODES:
                self.mark(key)
            self.inspect_pixel()

    def inspect_pixel(self):
        caption = "Пиксель не выбран"
        if self.point is not None:
            x, y = self.point
            side = "V" if x < self.images["source"].width // 2 else "S"
            caption = f"Пиксель ({x}, {y})    /    Канал {side}"
        self.coords.config(text=caption)
        rows = [f"{'Изображение':14}{'RGB':>14}{'V':>6}{'S':>9}"]
        for key, label in zip(MODES, ("Исходное", "ФНЧ", "ФВЧ")):
            rgb = v = s = "—"
            if self.point is not None and key in self.images:
                color = self.images[key].getpixel(self.point)
                rgb = str(color)
                v = max(color)
                s = f"{(v - min(color)) / v:.3f}" if v else "0.000"
            rows.append(f"{label:14}{rgb:>14}{v:>6}{s:>9}")
        self.values.config(text="\n".join(rows))


if __name__ == "__main__":
    Application().mainloop()
