import base64
from io import BytesIO

import matplotlib
# Используем бэкенд Agg для генерации графиков на сервере без графического интерфейса
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
from PIL import Image, ImageEnhance


def _image_to_base64(img: Image.Image) -> str:
    """Кодирует объект PIL.Image в строку Base64 (формат PNG) для вставки в HTML."""
    buffer = BytesIO()
    img.save(buffer, format='PNG')
    return base64.b64encode(buffer.getvalue()).decode('utf-8')


def _build_color_histogram(img: Image.Image, title: str) -> str:
    """Строит график распределения цветов (RGB) и возвращает его в Base64."""
    img_array = np.array(img)
    fig, ax = plt.subplots(figsize=(6, 4), dpi=100)

    channels = (
        (0, 'red', 'Красный (R)'),
        (1, 'green', 'Зелёный (G)'),
        (2, 'blue', 'Синий (B)'),
    )

    bins = np.arange(256)
    for idx, color, label in channels:
        hist, _ = np.histogram(img_array[:, :, idx], bins=256, range=(0, 256))
        ax.plot(bins, hist, color=color, label=label, linewidth=1.3, alpha=0.85)
        ax.fill_between(bins, hist, color=color, alpha=0.12)

    ax.set_title(title)
    ax.set_xlabel('Интенсивность канала (0–255)')
    ax.set_ylabel('Количество пикселей')
    ax.set_xlim(0, 255)
    ax.grid(True, linestyle='--', alpha=0.4)
    ax.legend()
    fig.tight_layout()

    buffer = BytesIO()
    fig.savefig(buffer, format='png')
    plt.close(fig)  # Освобождаем память после сохранения графика
    return base64.b64encode(buffer.getvalue()).decode('utf-8')


def process_contrast_image(file_stream, contrast_factor: float) -> dict:
    """
    Изменяет контраст изображения и формирует графики распределения цветов.
    contrast_factor = 1.0 — исходное изображение;
    < 1.0 — уменьшение контраста; > 1.0 — увеличение контраста.
    """
    # Открываем изображение и приводим к формату RGB (убираем альфа-канал PNG/RGBA)
    original_img = Image.open(file_stream).convert('RGB')

    # Изменяем контраст с помощью Pillow
    enhancer = ImageEnhance.Contrast(original_img)
    processed_img = enhancer.enhance(contrast_factor)

    return {
        'original_img': _image_to_base64(original_img),
        'processed_img': _image_to_base64(processed_img),
        'original_hist': _build_color_histogram(
            original_img, 'Распределение цветов: исходное изображение'
        ),
        'processed_hist': _build_color_histogram(
            processed_img, f'Распределение цветов: контраст ×{contrast_factor:.2f}'
        ),
    }