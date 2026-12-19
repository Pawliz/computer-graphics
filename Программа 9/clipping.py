"""
Модуль алгоритмов отсечения отрезков.

Содержит:
1. Алгоритм Сазерленда — Коэна.
2. Алгоритм разбиения средней точкой.
"""


def get_code(x, y, xmin, ymin, xmax, ymax):
    """
    Вычисление 4-битового кода точки.

    Биты:
    1 — слева;
    2 — выше;
    4 — ниже;
    8 — справа.
    """

    code = 0

    if x < xmin:
        code |= 1

    if y > ymax:
        code |= 2

    if y < ymin:
        code |= 4

    if x > xmax:
        code |= 8

    return code


def is_inside(x, y, rect):
    """Проверка принадлежности точки окну."""

    xmin, ymin, xmax, ymax = rect

    return (
        xmin <= x <= xmax
        and ymin <= y <= ymax
    )


def clip_cohen_sutherland(segment, rect):
    """
    Отсечение отрезка алгоритмом Сазерленда — Коэна.

    segment: (x1, y1, x2, y2)
    rect: (xmin, ymin, xmax, ymax)

    Возвращает отсечённый отрезок или None.
    """

    xmin, ymin, xmax, ymax = rect

    x1, y1, x2, y2 = segment

    code1 = get_code(x1, y1, xmin, ymin, xmax, ymax)
    code2 = get_code(x2, y2, xmin, ymin, xmax, ymax)

    while True:

        # Полная видимость

        if code1 == 0 and code2 == 0:
            return (x1, y1, x2, y2)

        # Тривиальная невидимость

        if code1 & code2:
            return None

        # Выбираем внешнюю точку

        code_out = code1 if code1 != 0 else code2

        # Вычисляем пересечение

        if code_out & 1:
            # Левая граница

            if x2 == x1:
                return None

            x = xmin
            y = y1 + (y2 - y1) * (xmin - x1) / (x2 - x1)

        elif code_out & 2:
            # Верхняя граница

            if y2 == y1:
                return None

            y = ymax
            x = x1 + (x2 - x1) * (ymax - y1) / (y2 - y1)

        elif code_out & 4:
            # Нижняя граница

            if y2 == y1:
                return None

            y = ymin
            x = x1 + (x2 - x1) * (ymin - y1) / (y2 - y1)

        else:
            # Правая граница

            if x2 == x1:
                return None

            x = xmax
            y = y1 + (y2 - y1) * (xmax - x1) / (x2 - x1)

        # Заменяем внешнюю точку точкой пересечения

        if code_out == code1:

            x1, y1 = x, y
            code1 = get_code(
                x1, y1, xmin, ymin, xmax, ymax
            )

        else:

            x2, y2 = x, y
            code2 = get_code(
                x2, y2, xmin, ymin, xmax, ymax
            )


def clip_midpoint(segment, rect, tolerance=0.25):
    """
    Отсечение методом разбиения средней точкой.

    Отрезок последовательно делится пополам.
    Полностью видимые части сохраняются,
    полностью невидимые отбрасываются.

    tolerance — точность определения границы.

    Возвращает один отсечённый отрезок или None.
    """

    xmin, ymin, xmax, ymax = rect

    x1, y1, x2, y2 = segment

    dx = x2 - x1
    dy = y2 - y1

    length = (dx * dx + dy * dy) ** 0.5

    if length == 0:

        if is_inside(x1, y1, rect):
            return segment

        return None

    intervals = []

    def point_at(t):
        return (
            x1 + dx * t,
            y1 + dy * t
        )

    def get_point_code(t):

        x, y = point_at(t)

        return get_code(
            x, y,
            xmin, ymin, xmax, ymax
        )

    def divide(t0, t1, depth=0):

        code1 = get_point_code(t0)
        code2 = get_point_code(t1)

        # Обе точки внутри — сохраняем отрезок

        if code1 == 0 and code2 == 0:

            intervals.append((t0, t1))
            return

        # Обе точки с одной стороны окна —
        # отрезок полностью невидим

        if code1 & code2:
            return

        # Достигнута необходимая точность

        if (
            depth >= 50
            or (t1 - t0) * length <= tolerance
        ):

            tm = (t0 + t1) / 2

            if get_point_code(tm) == 0:
                intervals.append((t0, t1))

            return

        # Деление отрезка средней точкой

        tm = (t0 + t1) / 2

        divide(t0, tm, depth + 1)
        divide(tm, t1, depth + 1)

    divide(0.0, 1.0)

    if not intervals:
        return None

    # Объединяем соседние видимые части

    intervals.sort()

    merged = []

    start, end = intervals[0]

    for next_start, next_end in intervals[1:]:

        if next_start <= end + 1e-10:

            end = max(end, next_end)

        else:

            merged.append((start, end))
            start, end = next_start, next_end

    merged.append((start, end))

    # Для прямоугольного выпуклого окна
    # видимая часть прямой является одним интервалом.

    start = merged[0][0]
    end = merged[-1][1]

    ax, ay = point_at(start)
    bx, by = point_at(end)

    return (ax, ay, bx, by)
