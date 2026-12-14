"""Лабораторная № 7, вариант 8. Фильтрация каналов HSV."""
from pathlib import Path

import numpy as np
from PIL import Image, ImageOps

MEAN = np.ones((3, 3), dtype=int)
LOG = np.array([
    [-1, -2, -3, -2, -1],
    [-2,  0,  4,  0, -2],
    [-3,  4, 16,  4, -3],
    [-2,  0,  4,  0, -2],
    [-1, -2, -3, -2, -1],
])


def load_image(path):
    with Image.open(path) as file:
        image = ImageOps.exif_transpose(file)
        if "A" in image.getbands() or "transparency" in image.info:
            rgba = image.convert("RGBA")
            image = Image.new("RGB", rgba.size, "white")
            image.paste(rgba, mask=rgba.getchannel("A"))
        return image.convert("RGB")


def save_image(image, path):
    if Path(path).suffix.lower() not in (".png", ".bmp"):
        raise ValueError("Выберите формат PNG или BMP.")
    image.save(path)


def convolve(channel, kernel):
    """Свёртка одного канала с повторением крайних пикселей."""
    h, w = channel.shape
    border = len(kernel) // 2
    padded = np.pad(channel, border, mode="edge")
    result = np.zeros_like(channel, dtype=float)
    for y, row in enumerate(kernel[::-1, ::-1]):
        for x, weight in enumerate(row):
            if weight:
                result += weight * padded[y:y+h, x:x+w]
    return result


def filter_channel(channel, mode):
    if mode == "low":
        return convolve(channel, MEAN) / 9
    if mode == "high":
        # Сумма положительных весов равна 32, отрицательных равна -32.
        return np.abs(convolve(channel, LOG)) / 32
    raise ValueError("Неизвестный фильтр.")


def filter_strip(rgb, mode):
    """Слева заменяем V, справа S. Тон сохраняем без вычисления угла."""
    value = rgb.max(axis=2)
    minimum = rgb.min(axis=2)
    delta = value - minimum
    sat = np.divide(delta, value, out=np.zeros_like(value), where=value > 0)

    # Цвет с тем же тоном при V = S = 1. Для серого принимаем H = 0.
    hue = (rgb - minimum[:, :, None]) / np.maximum(delta, 1)[:, :, None]
    hue[delta == 0] = (1, 0, 0)

    mid = rgb.shape[1] // 2
    value[:, :mid] = filter_channel(value, mode)[:, :mid]
    sat[:, mid:] = filter_channel(sat, mode)[:, mid:]

    color = 1 - sat[:, :, None] * (1 - hue)
    result = value[:, :, None] * color
    return np.rint(result.clip(0, 255)).astype(np.uint8)


def apply_filter(image, mode):
    """Полосы перекрываются на радиус ядра, чтобы не было швов."""
    source = image.convert("RGB")
    w, h = source.size
    output = Image.new("RGB", source.size)
    radius = 1 if mode == "low" else 2
    for y in range(0, h, 256):
        end = min(y + 256, h)
        top, bottom = max(0, y - radius), min(h, end + radius)
        strip = source.crop((0, top, w, bottom))
        data = filter_strip(np.asarray(strip, dtype=float), mode)
        output.paste(Image.fromarray(data[y-top:end-top]), (0, y))
    return output
