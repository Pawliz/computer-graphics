from __future__ import annotations

import math
import tkinter as tk
from tkinter import ttk, messagebox
from typing import Dict, List, Tuple

Vec3 = Tuple[float, float, float]
Edge = Tuple[int, int]

PHI = (1.0 + math.sqrt(5.0)) / 2.0


def dot(a: Vec3, b: Vec3) -> float:
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def sub(a: Vec3, b: Vec3) -> Vec3:
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def cross(a: Vec3, b: Vec3) -> Vec3:
    return (
        a[1] * b[2] - a[2] * b[1],
        a[2] * b[0] - a[0] * b[2],
        a[0] * b[1] - a[1] * b[0],
    )


def rotate_point(p: Vec3, ax: float, ay: float, az: float) -> Vec3:
    """Поворот точки вокруг X, затем Y, затем Z (углы в радианах)."""
    x, y, z = p

    cy, sy = math.cos(ax), math.sin(ax)
    y, z = y * cy - z * sy, y * sy + z * cy

    cx, sx = math.cos(ay), math.sin(ay)
    x, z = x * cx + z * sx, -x * sx + z * cx

    cz, sz = math.cos(az), math.sin(az)
    x, y = x * cz - y * sz, x * sz + y * cz

    return (x, y, z)


def create_icosahedron() -> Tuple[List[Vec3], List[Edge], List[Tuple[int, int, int]]]:
    """
    Создаёт правильный икосаэдр.
    Вершины задаются через золотое сечение φ.
    Рёбра и треугольные грани определяются по минимальному расстоянию.
    """
    vertices: List[Vec3] = [
        (0.0, -1.0, -PHI),
        (0.0, -1.0, PHI),
        (0.0, 1.0, -PHI),
        (0.0, 1.0, PHI),
        (-1.0, -PHI, 0.0),
        (-1.0, PHI, 0.0),
        (1.0, -PHI, 0.0),
        (1.0, PHI, 0.0),
        (-PHI, 0.0, -1.0),
        (-PHI, 0.0, 1.0),
        (PHI, 0.0, -1.0),
        (PHI, 0.0, 1.0),
    ]

    distances: Dict[Edge, float] = {}
    for i in range(len(vertices)):
        for j in range(i + 1, len(vertices)):
            delta = sub(vertices[i], vertices[j])
            distances[(i, j)] = math.sqrt(dot(delta, delta))

    edge_length = min(distances.values())
    edges = [
        edge for edge, length in distances.items()
        if abs(length - edge_length) < 1e-7
    ]

    edge_set = set(edges)
    faces: List[Tuple[int, int, int]] = []
    for i in range(len(vertices)):
        for j in range(i + 1, len(vertices)):
            if (i, j) not in edge_set:
                continue
            for k in range(j + 1, len(vertices)):
                if (i, k) not in edge_set or (j, k) not in edge_set:
                    continue

                a, b, c = vertices[i], vertices[j], vertices[k]
                normal = cross(sub(b, a), sub(c, a))
                center = (
                    (a[0] + b[0] + c[0]) / 3.0,
                    (a[1] + b[1] + c[1]) / 3.0,
                    (a[2] + b[2] + c[2]) / 3.0,
                )
                # Ориентируем нормаль каждой грани наружу.
                if dot(normal, center) < 0:
                    faces.append((i, k, j))
                else:
                    faces.append((i, j, k))

    if len(vertices) != 12 or len(edges) != 30 or len(faces) != 20:
        raise RuntimeError(
            "Ошибка построения икосаэдра: ожидались 12 вершин, "
            "30 рёбер и 20 граней."
        )

    return vertices, edges, faces


class IcosahedronApp(tk.Tk):
    def __init__(self) -> None:
        super().__init__()

        self.title("Лабораторная работа №11 — вариант 8")
        self.geometry("1180x760")
        self.minsize(900, 620)

        self.vertices, self.edges, self.faces = create_icosahedron()

        self.projection = tk.StringVar(value="central")
        self.angle_x = tk.DoubleVar(value=20.0)
        self.angle_y = tk.DoubleVar(value=-25.0)
        self.angle_z = tk.DoubleVar(value=0.0)
        self.camera_distance = tk.StringVar(value="4.5")
        self.show_vertices = tk.BooleanVar(value=True)
        self.show_numbers = tk.BooleanVar(value=False)
        self.show_hidden = tk.BooleanVar(value=True)
        self.status = tk.StringVar(value="Икосаэдр построен: 12 вершин, 30 рёбер, 20 граней.")

        self._build_interface()
        self._update_projection_controls()
        self.after(100, self.draw)

    def _build_interface(self) -> None:
        header = ttk.Label(
            self,
            text="Каркасное изображение икосаэдра",
            font=("TkDefaultFont", 16, "bold"),
        )
        header.pack(pady=(10, 5))

        main = ttk.Panedwindow(self, orient="horizontal")
        main.pack(fill="both", expand=True, padx=10, pady=5)

        panel = ttk.Frame(main, padding=8)
        view = ttk.Frame(main, padding=5)
        main.add(panel, weight=0)
        main.add(view, weight=1)

        ttk.Label(panel, text="Параметры построения", font=("TkDefaultFont", 11, "bold")).pack(
            anchor="w", pady=(0, 6)
        )

        projection_box = ttk.LabelFrame(panel, text="Тип проекции", padding=8)
        projection_box.pack(fill="x", pady=5)

        ttk.Radiobutton(
            projection_box, text="Центральная", variable=self.projection,
            value="central", command=self._on_projection_changed,
        ).pack(anchor="w")
        ttk.Radiobutton(
            projection_box, text="Ортогональная", variable=self.projection,
            value="orthographic", command=self._on_projection_changed,
        ).pack(anchor="w")

        self.camera_box = ttk.LabelFrame(panel, text="Параметры центральной проекции", padding=8)
        self.camera_box.pack(fill="x", pady=5)
        ttk.Label(self.camera_box, text="Расстояние до камеры D:").pack(anchor="w")
        self.camera_entry = ttk.Entry(self.camera_box, textvariable=self.camera_distance, width=12)
        self.camera_entry.pack(anchor="w", pady=(3, 0))
        ttk.Label(
            self.camera_box,
            text="D должно быть больше радиуса модели.",
            wraplength=230,
        ).pack(anchor="w", pady=(3, 0))

        rotation_box = ttk.LabelFrame(panel, text="Поворот модели (градусы)", padding=8)
        rotation_box.pack(fill="x", pady=5)

        for label, variable in (
            ("Вокруг X:", self.angle_x),
            ("Вокруг Y:", self.angle_y),
            ("Вокруг Z:", self.angle_z),
        ):
            line = ttk.Frame(rotation_box)
            line.pack(fill="x", pady=3)
            ttk.Label(line, text=label, width=12).pack(side="left")
            spin = ttk.Spinbox(
                line, from_=-180, to=180, increment=5, width=8,
                textvariable=variable,
            )
            spin.pack(side="right")
            spin.bind("<Return>", lambda _event: self.draw())
            spin.bind("<FocusOut>", lambda _event: self.draw())

        display_box = ttk.LabelFrame(panel, text="Отображение", padding=8)
        display_box.pack(fill="x", pady=5)

        ttk.Checkbutton(
            display_box, text="Показывать вершины",
            variable=self.show_vertices, command=self.draw,
        ).pack(anchor="w")
        ttk.Checkbutton(
            display_box, text="Номера вершин",
            variable=self.show_numbers, command=self.draw,
        ).pack(anchor="w")
        ttk.Checkbutton(
            display_box, text="Показывать невидимые рёбра пунктиром",
            variable=self.show_hidden, command=self.draw,
        ).pack(anchor="w")

        buttons = ttk.Frame(panel)
        buttons.pack(fill="x", pady=8)
        ttk.Button(buttons, text="Построить", command=self.draw).pack(fill="x", pady=3)
        ttk.Button(buttons, text="Сбросить поворот", command=self.reset_rotation).pack(
            fill="x", pady=3
        )

        ttk.Label(view, text="Результат проецирования", font=("TkDefaultFont", 11, "bold")).pack(
            anchor="w", pady=(0, 5)
        )
        self.canvas = tk.Canvas(
            view, bg="white", highlightthickness=1, highlightbackground="#999999"
        )
        self.canvas.pack(fill="both", expand=True)
        self.canvas.bind("<Configure>", lambda _event: self.draw())

        ttk.Label(
            self, textvariable=self.status, relief="sunken", anchor="w", padding=5
        ).pack(fill="x")

    def _on_projection_changed(self) -> None:
        self._update_projection_controls()
        self.draw()

    def _update_projection_controls(self) -> None:
        state = "normal" if self.projection.get() == "central" else "disabled"
        for child in self.camera_box.winfo_children():
            try:
                child.configure(state=state)
            except tk.TclError:
                pass

    def reset_rotation(self) -> None:
        self.angle_x.set(20.0)
        self.angle_y.set(-25.0)
        self.angle_z.set(0.0)
        self.draw()

    def _read_parameters(self) -> Tuple[float, float, float, float]:
        angle_values = (
            float(self.angle_x.get()),
            float(self.angle_y.get()),
            float(self.angle_z.get()),
        )
        if not all(math.isfinite(value) for value in angle_values):
            raise ValueError("Углы поворота должны быть конечными числами.")

        ax, ay, az = (math.radians(value) for value in angle_values)

        if self.projection.get() == "central":
            try:
                distance = float(self.camera_distance.get().replace(",", "."))
            except ValueError as exc:
                raise ValueError("Введите числовое расстояние до камеры D.") from exc
            # Максимальный радиус икосаэдра равен sqrt(1 + φ²).
            radius = math.sqrt(1.0 + PHI * PHI)
            if not math.isfinite(distance) or distance <= radius + 0.1:
                raise ValueError(
                    f"Для центральной проекции расстояние D должно быть больше "
                    f"{radius + 0.1:.2f}."
                )
        else:
            # В ортогональной проекции расстояние до камеры не используется.
            distance = 4.5

        return ax, ay, az, distance

    def _transform_vertices(self, angles: Tuple[float, float, float]) -> List[Vec3]:
        ax, ay, az = angles
        return [rotate_point(point, ax, ay, az) for point in self.vertices]

    def _project_vertices(
        self, points: List[Vec3], distance: float
    ) -> List[Tuple[float, float]]:
        result: List[Tuple[float, float]] = []
        for x, y, z in points:
            if self.projection.get() == "central":
                depth = distance - z
                if depth <= 1e-9:
                    raise ValueError("Точка оказалась за плоскостью проецирования.")
                # Центральная проекция на плоскость перед камерой:
                # x' = f*x/(D-z), y' = f*y/(D-z).
                focal_length = 3.0
                result.append((focal_length * x / depth, focal_length * y / depth))
            else:
                # Ортогональная проекция вдоль оси Z.
                result.append((x, y))
        return result

    def _visible_edges(self, points: List[Vec3], distance: float) -> set[Edge]:
        """Ребро видимо, если принадлежит хотя бы одной обращённой к наблюдателю грани."""
        edge_faces: Dict[Edge, List[int]] = {edge: [] for edge in self.edges}
        front_faces = set()

        for face_index, (i, j, k) in enumerate(self.faces):
            a, b, c = points[i], points[j], points[k]
            normal = cross(sub(b, a), sub(c, a))
            center = (
                (a[0] + b[0] + c[0]) / 3.0,
                (a[1] + b[1] + c[1]) / 3.0,
                (a[2] + b[2] + c[2]) / 3.0,
            )
            if self.projection.get() == "central":
                # Камера находится на положительной полуоси Z.
                view_direction = sub((0.0, 0.0, distance), center)
            else:
                # Для ортогональной проекции лучи наблюдения параллельны оси Z.
                view_direction = (0.0, 0.0, 1.0)
            if dot(normal, view_direction) > 1e-9:
                front_faces.add(face_index)

            for u, v in ((i, j), (j, k), (k, i)):
                edge = (min(u, v), max(u, v))
                edge_faces[edge].append(face_index)

        return {
            edge for edge, adjacent in edge_faces.items()
            if any(index in front_faces for index in adjacent)
        }

    def draw(self) -> None:
        if not hasattr(self, "canvas"):
            return

        self.canvas.delete("all")

        width = max(self.canvas.winfo_width(), 2)
        height = max(self.canvas.winfo_height(), 2)
        if width < 100 or height < 100:
            return

        try:
            ax, ay, az, distance = self._read_parameters()
            transformed = self._transform_vertices((ax, ay, az))
            projected = self._project_vertices(transformed, distance)
            visible_edges = self._visible_edges(transformed, distance)
        except (ValueError, TypeError) as error:
            self.status.set(f"Ошибка параметров: {error}")
            return

        xs = [p[0] for p in projected]
        ys = [p[1] for p in projected]
        min_x, max_x = min(xs), max(xs)
        min_y, max_y = min(ys), max(ys)
        range_x = max(max_x - min_x, 1e-6)
        range_y = max(max_y - min_y, 1e-6)

        margin = 65
        scale = min((width - 2 * margin) / range_x, (height - 2 * margin) / range_y)
        center_x = (min_x + max_x) / 2.0
        center_y = (min_y + max_y) / 2.0

        screen_points = [
            (
                width / 2.0 + (x - center_x) * scale,
                height / 2.0 - (y - center_y) * scale,
            )
            for x, y in projected
        ]

        # Сначала невидимые рёбра, затем видимые — так видимый каркас остаётся чётким.
        if self.show_hidden.get():
            for edge in self.edges:
                if edge in visible_edges:
                    continue
                self._draw_edge(screen_points, edge, fill="#aeb6c2", width=1, dash=(4, 4))

        for edge in self.edges:
            if edge in visible_edges:
                self._draw_edge(screen_points, edge, fill="#1f4e79", width=2)

        if self.show_vertices.get():
            for index, (x, y) in enumerate(screen_points):
                radius = 4
                self.canvas.create_oval(
                    x - radius, y - radius, x + radius, y + radius,
                    fill="#d62728", outline="white", width=1,
                )
                if self.show_numbers.get():
                    self.canvas.create_text(
                        x + 8, y - 9, text=str(index),
                        fill="#7f1d1d", anchor="sw",
                        font=("TkDefaultFont", 9, "bold"),
                    )

        projection_name = (
            "Центральная проекция"
            if self.projection.get() == "central"
            else "Ортогональная проекция"
        )
        self.canvas.create_text(
            12, 12, anchor="nw",
            text=f"{projection_name} | Икосаэдр",
            fill="#222222", font=("TkDefaultFont", 10, "bold"),
        )
        self.canvas.create_text(
            12, 32, anchor="nw",
            text="Синие линии — видимые рёбра; пунктир — невидимые",
            fill="#555555",
        )

        self.status.set(
            f"Икосаэдр: {len(self.vertices)} вершин, {len(self.edges)} рёбер, "
            f"{len(self.faces)} граней | {projection_name}"
        )

    def _draw_edge(
        self,
        points: List[Tuple[float, float]],
        edge: Edge,
        fill: str,
        width: int,
        dash: Tuple[int, int] | None = None,
    ) -> None:
        i, j = edge
        x1, y1 = points[i]
        x2, y2 = points[j]
        options = {"fill": fill, "width": width}
        if dash:
            options["dash"] = dash
        self.canvas.create_line(x1, y1, x2, y2, **options)


if __name__ == "__main__":
    try:
        app = IcosahedronApp()
        app.mainloop()
    except Exception as exc:
        # Ошибки инициализации показываются понятным сообщением.
        try:
            messagebox.showerror("Ошибка запуска", str(exc))
        except Exception:
            raise
