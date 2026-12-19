import tkinter as tk
from tkinter import ttk, messagebox

from clipping import (
    clip_cohen_sutherland,
    clip_midpoint
)


class ClippingApp:

    def __init__(self, root):

        self.root = root

        self.root.title(
            "Лабораторная работа №9 — Алгоритмы отсечения"
        )

        self.root.geometry("1100x750")
        self.root.minsize(850, 600)

        self.segments = []
        self.rect = None

        self.create_interface()

    # ---------------- ИНТЕРФЕЙС ----------------

    def create_interface(self):

        title = ttk.Label(
            self.root,
            text="Алгоритмы отсечения отрезков",
            font=("Arial", 20, "bold")
        )

        title.pack(pady=10)

        main_frame = ttk.Frame(self.root)
        main_frame.pack(
            fill="both",
            expand=True,
            padx=10,
            pady=5
        )

        # Левая панель

        settings = ttk.Frame(main_frame, width=300)
        settings.pack(
            side="left",
            fill="y",
            padx=(0, 10)
        )

        settings.pack_propagate(False)

        # Окно отсечения

        rect_frame = ttk.LabelFrame(
            settings,
            text="Окно отсечения",
            padding=10
        )

        rect_frame.pack(fill="x", pady=5)

        self.xmin = tk.StringVar(value="-100")
        self.ymin = tk.StringVar(value="-70")
        self.xmax = tk.StringVar(value="100")
        self.ymax = tk.StringVar(value="70")

        fields = [
            ("X min:", self.xmin),
            ("Y min:", self.ymin),
            ("X max:", self.xmax),
            ("Y max:", self.ymax)
        ]

        for i, (name, variable) in enumerate(fields):

            ttk.Label(
                rect_frame,
                text=name
            ).grid(
                row=i,
                column=0,
                sticky="w",
                padx=5,
                pady=4
            )

            ttk.Entry(
                rect_frame,
                textvariable=variable,
                width=15
            ).grid(
                row=i,
                column=1,
                padx=5,
                pady=4
            )

        # Отрезки

        segments_frame = ttk.LabelFrame(
            settings,
            text="Исходные отрезки",
            padding=10
        )

        segments_frame.pack(
            fill="both",
            expand=True,
            pady=5
        )

        ttk.Label(
            segments_frame,
            text="Каждая строка: x1 y1 x2 y2"
        ).pack(anchor="w", pady=3)

        self.segment_text = tk.Text(
            segments_frame,
            height=12,
            width=28,
            font=("Consolas", 10)
        )

        self.segment_text.pack(
            fill="both",
            expand=True
        )

        # Пример данных

        self.segment_text.insert(
            "1.0",
            "-150 0 150 0\n"
            "-50 -100 -50 100\n"
            "-150 -100 150 100\n"
            "-150 100 150 -100\n"
            "-50 20 50 20\n"
            "20 30 150 100\n"
            "-150 90 -120 100\n"
            "0 -150 0 150\n"
        )

        # Алгоритм

        algorithm_frame = ttk.LabelFrame(
            settings,
            text="Алгоритм отсечения",
            padding=10
        )

        algorithm_frame.pack(fill="x", pady=5)

        self.algorithm = tk.StringVar(
            value="Сазерленд — Коэн"
        )

        ttk.Combobox(
            algorithm_frame,
            textvariable=self.algorithm,
            values=[
                "Сазерленд — Коэн",
                "Разбиение средней точкой"
            ],
            state="readonly"
        ).pack(fill="x")

        # Кнопки

        ttk.Button(
            settings,
            text="Построить исходные отрезки",
            command=self.draw_original
        ).pack(fill="x", pady=4)

        ttk.Button(
            settings,
            text="Выполнить отсечение",
            command=self.run_clipping
        ).pack(fill="x", pady=4)

        ttk.Button(
            settings,
            text="Сравнить алгоритмы",
            command=self.compare_algorithms
        ).pack(fill="x", pady=4)

        ttk.Button(
            settings,
            text="Очистить",
            command=self.clear
        ).pack(fill="x", pady=4)

        # Правая область

        canvas_frame = ttk.LabelFrame(
            main_frame,
            text="Визуализация",
            padding=5
        )

        canvas_frame.pack(
            side="right",
            fill="both",
            expand=True
        )

        self.canvas = tk.Canvas(
            canvas_frame,
            bg="white",
            highlightthickness=1,
            highlightbackground="#aaaaaa"
        )

        self.canvas.pack(
            fill="both",
            expand=True
        )

        # Информация

        self.info = ttk.Label(
            self.root,
            text="Введите координаты и выполните отсечение.",
            relief="sunken",
            anchor="w"
        )

        self.info.pack(
            side="bottom",
            fill="x"
        )

    # ---------------- ПОЛУЧЕНИЕ ДАННЫХ ----------------

    def read_rect(self):

        xmin = float(self.xmin.get())
        ymin = float(self.ymin.get())
        xmax = float(self.xmax.get())
        ymax = float(self.ymax.get())

        if xmin >= xmax or ymin >= ymax:

            raise ValueError(
                "Координаты окна заданы неправильно.\n"
                "X min должен быть меньше X max,\n"
                "Y min должен быть меньше Y max."
            )

        return xmin, ymin, xmax, ymax

    def read_segments(self):

        text = self.segment_text.get(
            "1.0", "end"
        )

        segments = []

        for line_number, line in enumerate(
            text.splitlines(), start=1
        ):

            line = line.strip()

            if not line:
                continue

            parts = line.replace(",", " ").split()

            if len(parts) != 4:

                raise ValueError(
                    f"Строка {line_number}: "
                    "необходимо ввести 4 координаты."
                )

            try:

                values = tuple(
                    float(value) for value in parts
                )

            except ValueError:

                raise ValueError(
                    f"Строка {line_number}: "
                    "координаты должны быть числами."
                )

            segments.append(values)

        if not segments:

            raise ValueError(
                "Необходимо ввести хотя бы один отрезок."
            )

        return segments

    # ---------------- ПРЕОБРАЗОВАНИЕ КООРДИНАТ ----------------

    def prepare_coordinates(self, segments, rect):

        xmin, ymin, xmax, ymax = rect

        points = [
            (xmin, ymin),
            (xmax, ymax)
        ]

        for segment in segments:

            x1, y1, x2, y2 = segment

            points.extend([
                (x1, y1),
                (x2, y2)
            ])

        min_x = min(p[0] for p in points)
        max_x = max(p[0] for p in points)

        min_y = min(p[1] for p in points)
        max_y = max(p[1] for p in points)

        dx = max_x - min_x
        dy = max_y - min_y

        if dx == 0:
            dx = 1

        if dy == 0:
            dy = 1

        min_x -= dx * 0.1
        max_x += dx * 0.1

        min_y -= dy * 0.1
        max_y += dy * 0.1

        canvas_width = max(
            self.canvas.winfo_width(), 500
        )

        canvas_height = max(
            self.canvas.winfo_height(), 400
        )

        margin = 45

        scale = min(
            (canvas_width - 2 * margin) / (max_x - min_x),
            (canvas_height - 2 * margin) / (max_y - min_y)
        )

        def convert(x, y):

            px = margin + (x - min_x) * scale

            py = (
                canvas_height
                - margin
                - (y - min_y) * scale
            )

            return px, py

        return convert

    # ---------------- РИСОВАНИЕ ----------------

    def draw_scene(
        self,
        segments,
        rect,
        clipped=None,
        algorithm_name=None
    ):

        self.canvas.delete("all")

        convert = self.prepare_coordinates(
            segments, rect
        )

        xmin, ymin, xmax, ymax = rect

        # Координатные оси

        ox, oy = convert(0, 0)

        self.canvas.create_line(
            0, oy,
            self.canvas.winfo_width(), oy,
            fill="#dddddd"
        )

        self.canvas.create_line(
            ox, 0,
            ox, self.canvas.winfo_height(),
            fill="#dddddd"
        )

        # Окно отсечения

        x1, y1 = convert(xmin, ymax)
        x2, y2 = convert(xmax, ymin)

        self.canvas.create_rectangle(
            x1, y1, x2, y2,
            outline="blue",
            width=3
        )

        self.canvas.create_text(
            x1 + 5,
            y1 - 12,
            text="Окно отсечения",
            fill="blue",
            anchor="w"
        )

        # Исходные отрезки

        for segment in segments:

            ax, ay, bx, by = segment

            px1, py1 = convert(ax, ay)
            px2, py2 = convert(bx, by)

            self.canvas.create_line(
                px1, py1, px2, py2,
                fill="#aaaaaa",
                width=2,
                dash=(5, 3)
            )

        # Отсечённые отрезки

        if clipped is not None:

            for segment in clipped:

                if segment is None:
                    continue

                ax, ay, bx, by = segment

                px1, py1 = convert(ax, ay)
                px2, py2 = convert(bx, by)

                self.canvas.create_line(
                    px1, py1,
                    px2, py2,
                    fill="green",
                    width=3
                )

                self.canvas.create_oval(
                    px1 - 3, py1 - 3,
                    px1 + 3, py1 + 3,
                    fill="red",
                    outline="red"
                )

                self.canvas.create_oval(
                    px2 - 3, py2 - 3,
                    px2 + 3, py2 + 3,
                    fill="red",
                    outline="red"
                )

        # Легенда

        self.canvas.create_text(
            10, 10,
            text="Серый — исходные | Зеленый — видимые",
            anchor="nw",
            fill="black"
        )

        if algorithm_name:

            self.canvas.create_text(
                10, 30,
                text="Алгоритм: " + algorithm_name,
                anchor="nw",
                fill="blue"
            )

    # ---------------- ИСХОДНОЕ ИЗОБРАЖЕНИЕ ----------------

    def draw_original(self):

        try:

            self.rect = self.read_rect()
            self.segments = self.read_segments()

            self.draw_scene(
                self.segments,
                self.rect
            )

            self.info.config(
                text=f"Исходных отрезков: "
                     f"{len(self.segments)}"
            )

        except Exception as error:

            messagebox.showerror(
                "Ошибка ввода",
                str(error)
            )

    # ---------------- ОТСЕЧЕНИЕ ----------------

    def run_clipping(self):

        try:

            self.rect = self.read_rect()
            self.segments = self.read_segments()

            if self.algorithm.get() == "Сазерленд — Коэн":

                function = clip_cohen_sutherland

            else:

                function = clip_midpoint

            results = []

            for segment in self.segments:

                results.append(
                    function(segment, self.rect)
                )

            visible = sum(
                1 for item in results
                if item is not None
            )

            self.draw_scene(
                self.segments,
                self.rect,
                results,
                self.algorithm.get()
            )

            self.info.config(
                text=f"Всего отрезков: {len(self.segments)} | "
                     f"Видимых: {visible} | "
                     f"Удалено: {len(self.segments) - visible}"
            )

        except Exception as error:

            messagebox.showerror(
                "Ошибка",
                str(error)
            )

    # ---------------- СРАВНЕНИЕ ----------------

    def compare_algorithms(self):

        try:

            rect = self.read_rect()
            segments = self.read_segments()

            results_cohen = [
                clip_cohen_sutherland(s, rect)
                for s in segments
            ]

            results_midpoint = [
                clip_midpoint(s, rect)
                for s in segments
            ]

            window = tk.Toplevel(self.root)

            window.title(
                "Сравнение алгоритмов отсечения"
            )

            window.geometry("950x600")

            left = ttk.LabelFrame(
                window,
                text="Алгоритм Сазерленда — Коэна"
            )

            left.pack(
                side="left",
                fill="both",
                expand=True,
                padx=5,
                pady=5
            )

            right = ttk.LabelFrame(
                window,
                text="Разбиение средней точкой"
            )

            right.pack(
                side="right",
                fill="both",
                expand=True,
                padx=5,
                pady=5
            )

            canvas1 = tk.Canvas(
                left,
                bg="white"
            )

            canvas1.pack(
                fill="both",
                expand=True
            )

            canvas2 = tk.Canvas(
                right,
                bg="white"
            )

            canvas2.pack(
                fill="both",
                expand=True
            )

            # Временное использование основного холста
            # для вычисления общей системы координат

            original_canvas = self.canvas

            self.canvas = canvas1

            self.draw_on_canvas(
                canvas1,
                segments,
                rect,
                results_cohen
            )

            self.canvas = canvas2

            self.draw_on_canvas(
                canvas2,
                segments,
                rect,
                results_midpoint
            )

            self.canvas = original_canvas

            count1 = sum(
                r is not None for r in results_cohen
            )

            count2 = sum(
                r is not None for r in results_midpoint
            )

            ttk.Label(
                window,
                text=(
                    f"Видимых отрезков: "
                    f"Коэн — {count1}, "
                    f"средняя точка — {count2}"
                )
            ).pack(pady=5)

        except Exception as error:

            messagebox.showerror(
                "Ошибка сравнения",
                str(error)
            )

    def draw_on_canvas(
        self,
        canvas,
        segments,
        rect,
        results
    ):

        canvas.update_idletasks()

        xmin, ymin, xmax, ymax = rect

        points = [
            (xmin, ymin),
            (xmax, ymax)
        ]

        for s in segments:

            points.extend([
                (s[0], s[1]),
                (s[2], s[3])
            ])

        min_x = min(p[0] for p in points)
        max_x = max(p[0] for p in points)

        min_y = min(p[1] for p in points)
        max_y = max(p[1] for p in points)

        dx = max(max_x - min_x, 1)
        dy = max(max_y - min_y, 1)

        min_x -= dx * 0.1
        max_x += dx * 0.1
        min_y -= dy * 0.1
        max_y += dy * 0.1

        width = max(canvas.winfo_width(), 350)
        height = max(canvas.winfo_height(), 350)

        margin = 35

        scale = min(
            (width - 2 * margin) / (max_x - min_x),
            (height - 2 * margin) / (max_y - min_y)
        )

        def convert(x, y):

            return (
                margin + (x - min_x) * scale,
                height - margin - (y - min_y) * scale
            )

        x1, y1 = convert(xmin, ymax)
        x2, y2 = convert(xmax, ymin)

        canvas.create_rectangle(
            x1, y1, x2, y2,
            outline="blue",
            width=2
        )

        for s in segments:

            ax, ay = convert(s[0], s[1])
            bx, by = convert(s[2], s[3])

            canvas.create_line(
                ax, ay, bx, by,
                fill="#bbbbbb",
                dash=(4, 3)
            )

        for s in results:

            if s is None:
                continue

            ax, ay = convert(s[0], s[1])
            bx, by = convert(s[2], s[3])

            canvas.create_line(
                ax, ay, bx, by,
                fill="green",
                width=3
            )

    # ---------------- ОЧИСТКА ----------------

    def clear(self):

        self.canvas.delete("all")

        self.segment_text.delete(
            "1.0", "end"
        )

        self.info.config(
            text="Поле очищено."
        )

        self.segments = []
        self.rect = None


# ---------------- ЗАПУСК ----------------

if __name__ == "__main__":

    root = tk.Tk()

    app = ClippingApp(root)

    root.mainloop()
