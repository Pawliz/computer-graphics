
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import math


class ImageInterpolationApp:

    def __init__(self, root):
        self.root = root
        self.root.title("Лабораторная работа №8 — Интерполяция изображений")
        self.root.geometry("1100x750")

        self.original = None
        self.result = None

        self.original_photo = None
        self.result_photo = None

        self.create_interface()

    # ---------------- ИНТЕРФЕЙС ----------------

    def create_interface(self):

        title = ttk.Label(
            self.root,
            text="Интерполяция изображений",
            font=("Arial", 20, "bold")
        )
        title.pack(pady=12)

        settings = ttk.LabelFrame(
            self.root,
            text="Параметры преобразования",
            padding=10
        )
        settings.pack(fill="x", padx=10, pady=5)

        ttk.Button(
            settings,
            text="Загрузить изображение",
            command=self.load_image
        ).grid(row=0, column=0, padx=5, pady=7)

        ttk.Label(settings, text="Масштаб X:").grid(
            row=0, column=1, padx=5
        )

        self.scale_x = tk.StringVar(value="1.0")
        ttk.Entry(
            settings, textvariable=self.scale_x, width=8
        ).grid(row=0, column=2)

        ttk.Label(settings, text="Масштаб Y:").grid(
            row=0, column=3, padx=5
        )

        self.scale_y = tk.StringVar(value="1.0")
        ttk.Entry(
            settings, textvariable=self.scale_y, width=8
        ).grid(row=0, column=4)

        ttk.Label(settings, text="Поворот (градусы):").grid(
            row=1, column=1, padx=5
        )

        self.angle = tk.StringVar(value="0")
        ttk.Entry(
            settings, textvariable=self.angle, width=8
        ).grid(row=1, column=2)

        ttk.Label(settings, text="Скос X:").grid(
            row=1, column=3, padx=5
        )

        self.shear_x = tk.StringVar(value="0")
        ttk.Entry(
            settings, textvariable=self.shear_x, width=8
        ).grid(row=1, column=4)

        ttk.Label(settings, text="Скос Y:").grid(
            row=2, column=1, padx=5
        )

        self.shear_y = tk.StringVar(value="0")
        ttk.Entry(
            settings, textvariable=self.shear_y, width=8
        ).grid(row=2, column=2)

        ttk.Label(
            settings, text="Метод интерполяции:"
        ).grid(row=2, column=3, padx=5)

        self.method = tk.StringVar(value="Билинейная")

        ttk.Combobox(
            settings,
            textvariable=self.method,
            values=[
                "Ближайший сосед",
                "Билинейная",
                "Бикубическая"
            ],
            state="readonly",
            width=19
        ).grid(row=2, column=4, padx=5)

        ttk.Button(
            settings,
            text="Применить",
            command=self.apply_transform
        ).grid(row=3, column=0, padx=5, pady=12)

        ttk.Button(
            settings,
            text="Сравнить методы",
            command=self.compare_methods
        ).grid(row=3, column=1, columnspan=2, padx=5)

        ttk.Button(
            settings,
            text="Сохранить результат",
            command=self.save_image
        ).grid(row=3, column=3, columnspan=2, padx=5)

        # Область изображений

        images = ttk.Frame(self.root)
        images.pack(fill="both", expand=True, padx=10, pady=10)

        left = ttk.LabelFrame(
            images, text="Исходное изображение"
        )
        left.pack(side="left", fill="both", expand=True, padx=5)

        right = ttk.LabelFrame(
            images, text="Результат преобразования"
        )
        right.pack(side="right", fill="both", expand=True, padx=5)

        self.canvas_original = tk.Canvas(
            left, bg="#dddddd"
        )
        self.canvas_original.pack(
            fill="both", expand=True
        )

        self.canvas_result = tk.Canvas(
            right, bg="#dddddd"
        )
        self.canvas_result.pack(
            fill="both", expand=True
        )

        self.status = ttk.Label(
            self.root,
            text="Загрузите изображение",
            relief="sunken",
            anchor="w"
        )
        self.status.pack(fill="x", side="bottom")

    # ---------------- ЗАГРУЗКА ----------------

    def load_image(self):

        path = filedialog.askopenfilename(
            filetypes=[
                ("Изображения PNG и GIF", "*.png *.gif"),
                ("PNG", "*.png"),
                ("GIF", "*.gif")
            ]
        )

        if not path:
            return

        try:
            self.original = tk.PhotoImage(file=path)

            self.result = None

            self.show_image(
                self.original,
                self.canvas_original
            )

            self.canvas_result.delete("all")

            self.status.config(
                text="Изображение загружено: "
                     + str(self.original.width())
                     + " x "
                     + str(self.original.height())
            )

        except tk.TclError as error:
            messagebox.showerror(
                "Ошибка",
                "Не удалось открыть изображение.\n"
                "Используйте PNG или GIF.\n\n"
                + str(error)
            )

    # ---------------- РАБОТА С ПИКСЕЛЯМИ ----------------

    def get_pixel(self, image, x, y):

        w = image.width()
        h = image.height()

        if x < 0 or y < 0 or x >= w or y >= h:
            return (255, 255, 255)

        color = image.get(x, y)

        if isinstance(color, str):
            color = color.split()

        return tuple(int(v) for v in color[:3])

    def make_color(self, pixel):

        pixel = [
            max(0, min(255, round(v)))
            for v in pixel
        ]

        return "#{:02x}{:02x}{:02x}".format(*pixel)

    # ---------------- БЛИЖАЙШИЙ СОСЕД ----------------

    def nearest(self, image, x, y):

        return self.get_pixel(
            image,
            round(x),
            round(y)
        )

    # ---------------- БИЛИНЕЙНАЯ ИНТЕРПОЛЯЦИЯ ----------------

    def bilinear(self, image, x, y):

        x0 = math.floor(x)
        y0 = math.floor(y)

        a = x - x0
        b = y - y0

        p00 = self.get_pixel(image, x0, y0)
        p10 = self.get_pixel(image, x0 + 1, y0)
        p01 = self.get_pixel(image, x0, y0 + 1)
        p11 = self.get_pixel(image, x0 + 1, y0 + 1)

        result = []

        for channel in range(3):

            value = (
                (1-a)*(1-b)*p00[channel]
                + a*(1-b)*p10[channel]
                + (1-a)*b*p01[channel]
                + a*b*p11[channel]
            )

            result.append(value)

        return tuple(result)

    # ---------------- БИКУБИЧЕСКАЯ ИНТЕРПОЛЯЦИЯ ----------------

    def cubic_weights(self, t):

        # Кубическая интерполяция по четырём точкам:
        # -1, 0, 1, 2 (полином Лагранжа)

        return [
            -t*(t-1)*(t-2)/6,
            (t+1)*(t-1)*(t-2)/2,
            -(t+1)*t*(t-2)/2,
            (t+1)*t*(t-1)/6
        ]

    def bicubic(self, image, x, y):

        x0 = math.floor(x)
        y0 = math.floor(y)

        a = x - x0
        b = y - y0

        wx = self.cubic_weights(a)
        wy = self.cubic_weights(b)

        result = [0.0, 0.0, 0.0]

        for j in range(4):
            for i in range(4):

                pixel = self.get_pixel(
                    image,
                    x0 + i - 1,
                    y0 + j - 1
                )

                weight = wx[i] * wy[j]

                for channel in range(3):
                    result[channel] += (
                        pixel[channel] * weight
                    )

        return tuple(result)

    # ---------------- АФФИННЫЕ ПРЕОБРАЗОВАНИЯ ----------------

    def transform(self, image, method):

        sx = float(self.scale_x.get())
        sy = float(self.scale_y.get())

        angle = math.radians(
            float(self.angle.get())
        )

        shx = float(self.shear_x.get())
        shy = float(self.shear_y.get())

        if sx <= 0 or sy <= 0:
            raise ValueError(
                "Масштаб должен быть больше нуля."
            )

        if abs(shx) > 5 or abs(shy) > 5:
            raise ValueError(
                "Слишком большое значение скоса."
            )

        w = image.width()
        h = image.height()

        cos_a = math.cos(angle)
        sin_a = math.sin(angle)

        # Матрица масштабирования, поворота и скоса

        a = (cos_a - sin_a * shy) * sx
        c = (cos_a * shx - sin_a) * sy

        b = (sin_a + cos_a * shy) * sx
        d = (sin_a * shx + cos_a) * sy

        # Центр изображения

        cx = w / 2
        cy = h / 2

        tx = cx - a * cx - c * cy
        ty = cy - b * cx - d * cy

        # Новые координаты углов

        corners = [
            (0, 0),
            (w, 0),
            (0, h),
            (w, h)
        ]

        transformed = []

        for x, y in corners:

            nx = a*x + c*y + tx
            ny = b*x + d*y + ty

            transformed.append((nx, ny))

        min_x = min(p[0] for p in transformed)
        max_x = max(p[0] for p in transformed)

        min_y = min(p[1] for p in transformed)
        max_y = max(p[1] for p in transformed)

        out_w = max(1, math.ceil(max_x - min_x))
        out_h = max(1, math.ceil(max_y - min_y))

        # Ограничение размера результата

        if out_w > 1500 or out_h > 1500:
            raise ValueError(
                "Полученное изображение слишком большое. "
                "Уменьшите масштаб."
            )

        if out_w * out_h > 1500000:
            raise ValueError(
                "Слишком много пикселей для обработки."
            )

        # Обратная матрица

        det = a*d - b*c

        if abs(det) < 1e-10:
            raise ValueError(
                "Невозможно выполнить преобразование."
            )

        ia = d / det
        ib = -b / det
        ic = -c / det
        id_ = a / det

        # Создание выходного изображения

        result = tk.PhotoImage(
            width=out_w,
            height=out_h
        )

        for py in range(out_h):

            row = []

            for px in range(out_w):

                # Обратное преобразование координат

                xx = px + min_x
                yy = py + min_y

                x = (
                    ia * (xx - tx)
                    + ic * (yy - ty)
                )

                y = (
                    ib * (xx - tx)
                    + id_ * (yy - ty)
                )

                # За пределами изображения — белый цвет

                if x < 0 or y < 0 or x >= w or y >= h:

                    pixel = (255, 255, 255)

                elif method == "Ближайший сосед":

                    pixel = self.nearest(image, x, y)

                elif method == "Билинейная":

                    pixel = self.bilinear(image, x, y)

                else:

                    pixel = self.bicubic(image, x, y)

                row.append(self.make_color(pixel))

            result.put(
                "{" + " ".join(row) + "}",
                to=(0, py)
            )

        return result

    # ---------------- ПРИМЕНЕНИЕ ----------------

    def apply_transform(self):

        if self.original is None:
            messagebox.showwarning(
                "Внимание",
                "Сначала загрузите изображение."
            )
            return

        try:

            self.result = self.transform(
                self.original,
                self.method.get()
            )

            self.show_image(
                self.result,
                self.canvas_result
            )

            self.status.config(
                text="Преобразование выполнено. "
                     "Размер результата: "
                     + str(self.result.width())
                     + " x "
                     + str(self.result.height())
            )

        except Exception as error:

            messagebox.showerror(
                "Ошибка",
                str(error)
            )

    # ---------------- СРАВНЕНИЕ МЕТОДОВ ----------------

    def compare_methods(self):

        if self.original is None:
            messagebox.showwarning(
                "Внимание",
                "Сначала загрузите изображение."
            )
            return

        try:

            window = tk.Toplevel(self.root)

            window.title(
                "Сравнение методов интерполяции"
            )

            window.geometry("1050x650")

            methods = [
                "Ближайший сосед",
                "Билинейная",
                "Бикубическая"
            ]

            for i, method in enumerate(methods):

                image = self.transform(
                    self.original,
                    method
                )

                frame = ttk.LabelFrame(
                    window,
                    text=method
                )

                frame.grid(
                    row=0,
                    column=i,
                    padx=8,
                    pady=10,
                    sticky="n"
                )

                # Уменьшенная копия для просмотра

                factor = max(
                    1,
                    math.ceil(
                        max(
                            image.width(),
                            image.height()
                        ) / 300
                    )
                )

                preview = image.subsample(
                    factor,
                    factor
                )

                label = tk.Label(
                    frame,
                    image=preview
                )

                label.image = preview
                label.pack(padx=5, pady=5)

                ttk.Label(
                    frame,
                    text="Размер: "
                    + str(image.width())
                    + " x "
                    + str(image.height())
                ).pack(pady=5)

                # Сохраняем полные результаты в окне

                if not hasattr(window, "images"):
                    window.images = []

                window.images.append(image)

        except Exception as error:

            messagebox.showerror(
                "Ошибка сравнения",
                str(error)
            )

    # ---------------- ОТОБРАЖЕНИЕ ----------------

    def show_image(self, image, canvas):

        canvas.delete("all")

        canvas.config(
            scrollregion=(
                0,
                0,
                image.width(),
                image.height()
            )
        )

        canvas.create_image(
            5,
            5,
            image=image,
            anchor="nw"
        )

        if canvas == self.canvas_original:
            self.original_photo = image
        else:
            self.result_photo = image

    # ---------------- СОХРАНЕНИЕ ----------------

    def save_image(self):

        if self.result is None:
            messagebox.showwarning(
                "Внимание",
                "Сначала выполните преобразование."
            )
            return

        path = filedialog.asksaveasfilename(
            defaultextension=".png",
            filetypes=[
                ("PNG изображение", "*.png"),
                ("GIF изображение", "*.gif")
            ]
        )

        if path:

            try:

                self.result.write(
                    path,
                    format="png"
                    if path.lower().endswith(".png")
                    else "gif"
                )

                messagebox.showinfo(
                    "Сохранение",
                    "Изображение успешно сохранено!"
                )

            except Exception as error:

                messagebox.showerror(
                    "Ошибка сохранения",
                    str(error)
                )


# ---------------- ЗАПУСК ПРОГРАММЫ ----------------

if __name__ == "__main__":

    root = tk.Tk()

    app = ImageInterpolationApp(root)

    root.mainloop()
