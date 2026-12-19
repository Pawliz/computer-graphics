"""Лабораторная № 14, вариант 8. Алгоритм Варнока для выпуклых граней."""
from dataclasses import dataclass
from pathlib import Path

from PIL import Image, ImageDraw

# Вершины идут против часовой стрелки. Наблюдатель со стороны +Z.
SHAPES = [
    [(-6, 1), (-5, -1.5), (-1, -1.5), (0, 1), (-1, 3.5), (-5, 3.5)],
    [(-2, 1.5), (2, -1.5), (6, 1.5), (2, 4.5)],
    [(-5, -4), (3, -4), (-1, 4)],
    [(0, -2), (3, -4.5), (6, -2), (5, 1.5), (2, 1.5)],
    [(-6, -1.5), (4, -4), (4, -2.25), (-6, 0.25)],
]
# Коэффициенты a, b, c задают плоскость z = ax + by + c.
PLANES = [(.3, 0, 3), (-.3, 0, 3.5), (0, -.5, 3), (.25, 0, 2.5), (-.25, 0, 3.75)]
COLORS = ['#427AD2', '#14A28F', '#F6AE32', '#E46557', '#8856BD']
OUT, IN, CROSS, COVER = 'Внешний', 'Внутренний', 'Пересекает', 'Охватывает'
EPS = 1e-10


def depth(i, x, y):
    a, b, c = PLANES[i]
    return a * x + b * y + c


def scene():
    return [[(x, y, depth(i, x, y)) for x, y in p] for i, p in enumerate(SHAPES)]


def save_obj(path):
    lines = ['o Warnock']
    first = 1
    for i, polygon in enumerate(scene(), 1):
        lines += [f'v {x:g} {y:g} {z:g}' for x, y, z in polygon]
        indices = range(first, first + len(polygon))
        lines += [f'g P{i}', 'f ' + ' '.join(map(str, indices))]
        first += len(polygon)
    Path(path).write_text('\n'.join(lines) + '\n', encoding='ascii')


def edges(polygon):
    """Левая полуплоскость каждого ребра задаётся как ax + by + c >= 0."""
    for (x, y), (u, v) in zip(polygon, polygon[1:] + polygon[:1]):
        yield y - v, u - x, x * v - y * u


EDGES = [list(edges(p)) for p in SHAPES]
BOUNDS = []
for polygon in SHAPES:
    xs, ys = zip(*polygon)
    BOUNDS.append((min(xs), min(ys), max(xs), max(ys)))


def inside(i, x, y):
    return all(a * x + b * y + c >= -EPS for a, b, c in EDGES[i])


def classify(i, rect):
    """Проверка по осям X, Y и нормалям рёбер многоугольника."""
    l, b, r, t = rect
    x0, y0, x1, y1 = BOUNDS[i]
    if r < x0 or t < y0 or l > x1 or b > y1:
        return OUT
    if l <= x0 and b <= y0 and r >= x1 and t >= y1:
        return IN
    covers = True
    for a, k, c in EDGES[i]:
        if max(a*l, a*r) + max(k*b, k*t) + c < -EPS:
            return OUT
        if min(a*l, a*r) + min(k*b, k*t) + c < -EPS:
            covers = False
    return COVER if covers else CROSS


def split(box):
    """Прямоугольники задаются как [x0, x1) × [y0, y1) в пикселях."""
    x0, y0, x1, y1 = box
    xm, ym = (x0 + x1) // 2, (y0 + y1) // 2
    for y, v in ((y0, ym), (ym, y1)):
        for x, u in ((x0, xm), (xm, x1)):
            if x < u and y < v:
                yield x, y, u, v


@dataclass
class Window:
    box: tuple
    relations: tuple
    action: str
    face: int = -1


def analyze(box, rect, parent):
    rel = tuple(old if old in (OUT, COVER) else classify(i, rect)
                for i, old in enumerate(parent))
    ids = [i for i, kind in enumerate(rel) if kind != OUT]
    if not ids:
        return Window(box, rel, 'Фон')
    if len(ids) == 1:
        i = ids[0]
        return Window(box, rel, 'Заливка' if rel[i] == COVER else 'Часть грани', i)
    left, bottom, right, top = rect
    corners = [(x, y) for x in (left, right) for y in (bottom, top)]
    # При равной глубине выигрывает грань с меньшим номером.
    for i in ids:
        if rel[i] == COVER and all(
            (depth(i, x, y), -i) >= (depth(j, x, y), -j)
            for j in ids for x, y in corners
        ):
            return Window(box, rel, 'Ближе во всех углах', i)
    x0, y0, x1, y1 = box
    if x1 - x0 == y1 - y0 == 1:
        x, y = (left + right) / 2, (bottom + top) / 2
        hits = [i for i in ids if inside(i, x, y)]
        if hits:
            # На линии пересечения плоскостей исключаем ошибку округления.
            best = max(depth(i, x, y) for i in hits)
            face = next(i for i in hits if depth(i, x, y) >= best - EPS)
            return Window(box, rel, 'По центру пикселя', face)
        return Window(box, rel, 'Фон')
    return Window(box, rel, 'Деление')


class Warnock:
    def __init__(self, width=640, height=480, zoom=100):
        self.width, self.height = width, height
        self.scale = min(width / 16, height / 12) * zoom / 100
        self.levels = []
        todo = [((0, 0, width, height), [IN] * len(SHAPES))]
        while todo:
            level, children = [], []
            for box, parent in todo:
                node = analyze(box, self.world(box), parent)
                level.append(node)
                if node.action == 'Деление':
                    children.extend((b, node.relations) for b in split(box))
            self.levels.append(level)
            todo = children

    def world(self, box):
        x, y, u, v = box
        cx, cy = self.width / 2, self.height / 2
        return ((x - cx) / self.scale, (cy - v) / self.scale,
                (u - cx) / self.scale, (cy - y) / self.scale)

    def locate(self, level, x, y):
        for k in range(level, -1, -1):
            for node in self.levels[k]:
                a, b, c, d = node.box
                if a <= x < c and b <= y < d:
                    return k, node

    def render(self, level, borders=False):
        image = Image.new('RGB', (self.width, self.height), 'white')
        draw = ImageDraw.Draw(image)
        for nodes in self.levels[:level + 1]:
            for node in nodes:
                x, y, u, v = node.box
                i = node.face
                if node.action == 'Часть грани':
                    # Отдельная грань: проверяем центры пикселей только её окна.
                    for row in range(y, v):
                        py = (self.height / 2 - row - .5) / self.scale
                        for col in range(x, u):
                            px = (col + .5 - self.width / 2) / self.scale
                            if inside(i, px, py):
                                draw.point((col, row), COLORS[i])
                elif i >= 0:
                    image.paste(COLORS[i], node.box)
                elif node.action == 'Деление' and nodes is self.levels[level]:
                    image.paste('#EBF0F6', node.box)
                if borders and min(u - x, v - y) >= 5:
                    draw.rectangle((x, y, u - 1, v - 1), outline='#8495A8')
        return image
