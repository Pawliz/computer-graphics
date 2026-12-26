"""Чайкин, Безье и Ду-Сабин. Номера вершин в памяти начинаются с нуля."""
from pathlib import Path

import numpy as np


def demo_grid():
    heights = [[0, 4, 4, 0], [1, 5, 6, 2], [4, 0, 0, 4], [3, 0, 1, 4]]
    return np.array([[(2*j, 2*i, z) for j, z in enumerate(row)]
                     for i, row in enumerate(heights)], float)


def cube():
    points = [[-2, -2, -2], [2, -2, -2], [2, 2, -2], [-2, 2, -2],
              [-2, -2, 2], [2, -2, 2], [2, 2, 2], [-2, 2, 2]]
    faces = [[0, 3, 2, 1], [4, 5, 6, 7], [0, 1, 5, 4],
             [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7]]
    return np.array(points, float), faces


def grid_faces(rows, cols):
    return [[k, k+1, k+cols+1, k+cols] for i in range(rows-1)
            for k in range(i*cols, (i+1)*cols-1)]


def bezier(grid, steps=12):
    """Тензорное произведение двух базисов Бернштейна."""
    grid = np.asarray(grid, float)
    if grid.ndim != 3 or grid.shape[2] != 3 or min(grid.shape[:2]) < 2:
        raise ValueError(
            "Нужна прямоугольная сетка точек x,y,z размером от 2 × 2.")
    if steps < 1:
        raise ValueError("Нужно хотя бы одно разбиение.")

    def basis(count):
        t = np.linspace(0, 1, steps+1)[:, None]
        b = np.ones_like(t)
        for _ in range(count-1):
            zero = np.zeros_like(t)
            b = np.hstack((b*(1-t), zero)) + np.hstack((zero, b*t))
        return b

    u, v = map(basis, grid.shape[:2])
    points = np.einsum("ui,vj,ijc->uvc", u, v, grid, optimize=True)
    return points.reshape(-1, 3), grid_faces(steps+1, steps+1)


def subdivision(vertices, faces):
    """Строим грани трёх видов и сохраняем согласованный порядок обхода."""
    points, inner, bridges, caps = [], [], [], []
    edge, following, around = {}, {}, {}
    for face in faces:
        if len(set(face)) != len(face) or len(face) < 3:
            raise ValueError("Для грани нужны как минимум три разные вершины.")
        if min(face) < 0 or max(face) >= len(vertices):
            raise ValueError("Номер вершины в грани вне диапазона.")
        p = vertices[list(face)]
        center = p.mean(axis=0)
        mid = (p + np.roll(p, -1, axis=0)) / 2
        corners = (p + center + mid + np.roll(mid, 1, axis=0)) / 4
        ids = list(range(len(points), len(points)+len(face)))
        points.extend(corners)
        inner.append(ids)
        for i, b in enumerate(face):
            pair = face[i-1], b
            if pair in edge:
                raise ValueError("Проверьте направление обхода соседних граней.")
            edge[pair] = ids[i-1]
            following[ids[i-1]] = ids[i]

    # Соединяем две новые кромки, лежащие по сторонам исходного ребра.
    for (a, b), x in edge.items():
        if (b, a) not in edge:
            raise ValueError(
                "Замкните сетку. У каждого ребра должны быть две грани.")
        y = edge[b, a]
        if a < b:
            bridges.append([following[x], x, following[y], y])
        around[following[y]] = x

    # Обходим кольцо новых точек вокруг каждой старой вершины.
    while around:
        start = k = next(iter(around))
        ring = []
        while k in around:
            ring.append(k)
            k = around.pop(k)
        if k != start or len(ring) < 3:
            raise ValueError("Проверьте грани вокруг вершины.")
        caps.append(ring)
    return np.array(points), inner + bridges + caps


def doo_sabin(vertices, faces, steps=1):
    points = np.asarray(vertices, float)
    if points.ndim != 2 or points.shape[1] != 3 or not len(faces):
        raise ValueError("Задайте вершины x y z и грани замкнутого тела.")
    for _ in range(steps):
        points, faces = subdivision(points, faces)
    return points, faces


def chaikin(points, steps):
    """Отсекаем углы незамкнутой ломаной по четвертям каждого звена."""
    p = np.asarray(points, float)
    if p.ndim != 2 or len(p) < 2:
        raise ValueError("Задайте не менее двух точек.")
    for _ in range(steps):
        a, b = p[:-1], p[1:]
        p = np.stack((3*a+b, a+3*b), axis=1).reshape(-1, p.shape[1]) / 4
    return p


def obj_lines(points, faces):
    for x, y, z in points:
        yield f"v {x:.12g} {y:.12g} {z:.12g}"
    for face in faces:
        yield "f " + " ".join(str(i+1) for i in face)


def save_obj(path, points, faces, curve=False):
    lines = list(obj_lines(points, faces))
    if curve:
        lines.append("l " + " ".join(str(i+1) for i in range(len(points))))
    elif not faces:
        lines.extend(f"p {i+1}" for i in range(len(points)))
    Path(path).write_text("\n".join(lines)+"\n", encoding="utf-8")
