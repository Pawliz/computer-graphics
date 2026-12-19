"""Модель в памяти, построение икосаэдра и обмен геометрией Wavefront OBJ."""
from dataclasses import dataclass
from itertools import combinations, product
from pathlib import Path

import numpy as np


@dataclass
class Mesh:
    name: str
    vertices: np.ndarray
    faces: list
    lines: list

    def scaled(self, k):
        return Mesh(self.name, self.vertices * k, self.faces, self.lines)


def icosahedron():
    """Вершины получаем циклической перестановкой (0, ±1, ±φ)."""
    phi = (1 + np.sqrt(5)) / 2
    points = [np.roll((0, a, b*phi), i)
              for i in range(3) for a, b in product((-1, 1), repeat=2)]
    v = np.array(points)
    adjacent = np.isclose(np.linalg.norm(v[:, None] - v, axis=2), 2)
    faces = []
    for a, b, c in combinations(range(len(v)), 3):
        if adjacent[a, b] and adjacent[b, c] and adjacent[c, a]:
            normal = np.cross(v[b] - v[a], v[c] - v[a])
            if normal @ v[a] < 0:
                b, c = c, b
            faces.append((a, b, c))
    return Mesh("Icosahedron", v, faces, [])


def records(mesh):
    yield "o " + mesh.name
    for point in mesh.vertices:
        yield "v " + " ".join(f"{x:.12g}" for x in point)
    for tag, parts in (("f", mesh.faces), ("l", mesh.lines)):
        for part in parts:
            yield tag + " " + " ".join(str(i + 1) for i in part)
    if not mesh.faces and not mesh.lines:
        for i in range(len(mesh.vertices)):
            yield f"p {i + 1}"


def read_obj(path):
    """Читаем геометрию. У записей v/vt/vn берём индекс вершины."""
    name, v, faces, lines = Path(path).stem, [], [], []
    for n, line in enumerate(
            Path(path).read_text(encoding="utf-8-sig").splitlines(), 1):
        tokens = line.partition("#")[0].split()
        if not tokens:
            continue
        tag, *args = tokens
        if tag == "o" and args:
            name = " ".join(args)
        elif tag == "v":
            xyz = list(map(float, args[:3]))
            if len(xyz) != 3 or not np.isfinite(xyz).all():
                raise ValueError(f"Строка {n}. Нужны три конечные координаты.")
            v.append(xyz)
        elif tag in ("f", "l"):
            ids = [int(s.split("/")[0]) for s in args]
            part = tuple(i-1 if i >= 0 else len(v)+i for i in ids)
            if len(set(part)) < (3 if tag == "f" else 2):
                raise ValueError(f"Строка {n}. Недостаточно разных вершин.")
            if min(part) < 0 or max(part) >= len(v):
                raise ValueError(f"Строка {n}. Ошибка индекса вершины.")
            (faces if tag == "f" else lines).append(part)
    if not v:
        raise ValueError("В файле отсутствуют вершины.")
    return Mesh(name, np.array(v), faces, lines)


def save_obj(path, mesh):
    """Повторным чтением проверяем координаты и порядок обхода граней."""
    Path(path).write_text("\n".join(records(mesh)) + "\n", encoding="utf-8")
    check = read_obj(path)
    if (check.faces != mesh.faces or check.lines != mesh.lines or
            check.vertices.shape != mesh.vertices.shape or
            not np.allclose(check.vertices, mesh.vertices, rtol=1e-10, atol=0)):
        raise ValueError("Геометрия после записи изменилась.")


def project(v, azimuth, elevation, perspective):
    """Координаты для экрана. Исходная сетка остаётся в мировых координатах."""
    a, e = np.radians([azimuth, elevation])
    ca, sa, ce, se = np.cos(a), np.sin(a), np.cos(e), np.sin(e)
    view = np.array([[ca, -sa, 0], [-sa*se, -ca*se, -ce], [-sa*ce, -ca*ce, se]])
    p = v - (v.min(axis=0) + v.max(axis=0)) / 2
    p = p @ view.T / (np.linalg.norm(p, axis=1).max() or 1)
    if perspective:
        p[:, :2] *= 3 / (3 - p[:, 2:])
        p[:, 2] = 1 / (3 - p[:, 2])
    return p


def raster(xy, z, faces, colors, w, h):
    """Делим выпуклые грани на треугольники и сравниваем глубину в пикселях."""
    picture = np.full((h, w, 3), 255, np.uint8)
    depth = np.full((h, w), -np.inf)
    for face, color in zip(faces, colors):
        for i in range(1, len(face)-1):
            ids = [face[0], face[i], face[i+1]]
            a, b, c = xy[ids]
            x0, y0 = np.maximum(0, np.floor(xy[ids].min(axis=0)).astype(int))
            x1, y1 = np.minimum([w, h], np.ceil(xy[ids].max(axis=0)).astype(int))
            if x1 <= x0 or y1 <= y0:
                continue
            y, x = np.ogrid[y0:y1, x0:x1]
            u, v = b-a, c-a
            det = u[0]*v[1] - u[1]*v[0]
            if abs(det) < 1e-8:
                continue
            s = ((x-a[0])*v[1] - (y-a[1])*v[0]) / det
            t = ((y-a[1])*u[0] - (x-a[0])*u[1]) / det
            r = 1 - s - t
            za, zb, zc = z[ids]
            value = r*za + s*zb + t*zc
            area = depth[y0:y1, x0:x1]
            mask = (r >= -1e-9) & (s >= -1e-9) & (t >= -1e-9) & (value > area)
            area[mask] = value[mask]
            tile = picture[y0:y1, x0:x1]
            tile[mask] = color
            # Обводим внешние рёбра грани, пропуская диагонали.
            edge = r*abs(det) < np.linalg.norm(c-b)
            if i == 1:
                edge |= t*abs(det) < np.linalg.norm(u)
            if i == len(face)-2:
                edge |= s*abs(det) < np.linalg.norm(v)
            tile[mask & edge] = (25, 50, 74)
    return picture
