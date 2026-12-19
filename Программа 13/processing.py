"""Лабораторная № 13. Отсечение многоугольника и растровое заполнение."""
from math import ceil, isfinite

from PIL import Image


def side(a, b, p):
    """Знак определителя задаёт сторону от прямой AB."""
    return ((b[0] - a[0]) * (p[1] - a[1])
            - (b[1] - a[1]) * (p[0] - a[0]))


def check(points, name):
    try:
        poly = [(float(x), float(y)) for x, y in points]
        if not all(isfinite(x) and isfinite(y) for x, y in poly):
            raise ValueError
    except (TypeError, ValueError, OverflowError):
        raise ValueError(f"{name}. Укажите пары чисел x и y.") from None
    if len(poly) < 3:
        raise ValueError(f"{name}. Требуется не менее трёх вершин.")
    if len(set(poly)) != len(poly):
        raise ValueError(f"{name}. Уберите повторы вершин, включая первую.")
    if not any(side(poly[0], poly[1], p) for p in poly[2:]):
        raise ValueError(f"{name}. Все вершины лежат на одной прямой.")
    return poly


def clip_steps(subject, window):
    """Исходный контур и результат после каждой стороны окна."""
    poly = check(subject, "Многоугольник")
    q = check(window, "Окно")
    edges = list(zip(q, q[1:] + q[:1]))
    # У выпуклого окна все вершины с одной стороны от каждого ребра.
    signs = {d > 0 for a, b in edges for p in q if (d := side(a, b, p))}
    if len(signs) != 1:
        raise ValueError("Обойдите вершины выпуклого окна по порядку.")
    direction = 1 if True in signs else -1

    steps = [poly]
    for a, b in edges:
        out = []
        for p, r in zip(poly[-1:] + poly[:-1], poly):
            u = direction * side(a, b, p)
            v = direction * side(a, b, r)
            if u < 0 < v or v < 0 < u:
                t = u / (u - v)
                out.append((p[0] + t * (r[0] - p[0]),
                            p[1] + t * (r[1] - p[1])))
            if v >= 0:
                out.append(r)
        steps.append(out)
        poly = out
    return steps


def first_pixel(value):
    """Первый центр пикселя не левее (не выше) заданной границы."""
    return ceil(round(value, 9) - 0.5)


def raster(vertices, size):
    """Маска по чётности пересечений строки с рёбрами контура."""
    width, height = size
    mask = Image.new("L", size)
    if len(vertices) < 3:
        return mask
    rows = [[] for _ in range(height)]
    for a, b in zip(vertices, vertices[1:] + vertices[:1]):
        (x1, y1), (x2, y2) = sorted((a, b), key=lambda p: p[1])
        if y1 == y2:
            continue
        dx = (x2 - x1) / (y2 - y1)
        start = max(0, first_pixel(y1))
        stop = min(height, first_pixel(y2))
        for y in range(start, stop):
            rows[y].append(x1 + (y + 0.5 - y1) * dx)

    for y, xs in enumerate(rows):
        xs.sort()
        for left, right in zip(xs[::2], xs[1::2]):
            x1 = max(0, first_pixel(left))
            x2 = min(width, first_pixel(right))
            if x1 < x2:
                mask.paste(255, (x1, y, x2, y + 1))
    return mask
