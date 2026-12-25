import base64
from datetime import datetime
from io import BytesIO

import matplotlib
# Используем бэкенд Agg для генерации графиков на сервере без графического интерфейса
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFont, UnidentifiedImageError

ALLOWED_IMAGE_FORMATS = ('JPEG', 'PNG')


class InvalidImageError(ValueError):
    """Исключение при загрузке повреждённого файла или файла неподдерживаемого формата."""


def validate_image_stream(file_stream) -> None:
    """Проверяет реальное содержимое файла (сигнатуру и структуру изображения)."""
    try:
        file_stream.seek(0)
        with Image.open(file_stream) as img:
            if img.format not in ALLOWED_IMAGE_FORMATS:
                raise InvalidImageError(
                    'Файл не является корректным изображением формата JPEG или PNG.'
                )
            img.verify()
    except InvalidImageError:
        raise
    except (UnidentifiedImageError, OSError, ValueError) as exc:
        raise InvalidImageError(
            'Не удалось прочитать изображение: файл повреждён или имеет подменённое расширение.'
        ) from exc
    finally:
        file_stream.seek(0)


def _load_font(font_size: int):
    """Загружает масштабируемый шрифт TrueType с резервным вариантом."""
    font_candidates = (
        'DejaVuSans.ttf',
        '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',
        'arial.ttf',
        'C:/Windows/Fonts/arial.ttf',
    )
    for path in font_candidates:
        try:
            return ImageFont.truetype(path, size=font_size)
        except OSError:
            continue
    try:
        return ImageFont.load_default(size=font_size)
    except TypeError:
        return ImageFont.load_default()


def _add_timestamp(img: Image.Image) -> Image.Image:
    """Наносит метку текущей даты и времени в правый нижний угол изображения."""
    timestamp_text = datetime.now().strftime('%d.%m.%Y %H:%M:%S')
    base = img.convert('RGBA')
    overlay = Image.new('RGBA', base.size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)

    font_size = max(14, min(base.width, base.height) // 22)
    font = _load_font(font_size)

    bbox = draw.textbbox((0, 0), timestamp_text, font=font)
    text_w = bbox[2] - bbox[0]
    text_h = bbox[3] - bbox[1]

    padding = max(8, font_size // 2)
    margin = max(10, min(base.width, base.height) // 40)

    x = max(margin, base.width - text_w - padding * 2 - margin)
    y = max(margin, base.height - text_h - padding * 2 - margin)

    rect = (x, y, x + text_w + padding * 2, y + text_h + padding * 2)
    draw.rectangle(rect, fill=(0, 0, 0, 170))
    draw.text(
        (x + padding - bbox[0], y + padding - bbox[1]),
        timestamp_text,
        font=font,
        fill=(255, 255, 255, 255),
    )

    return Image.alpha_composite(base, overlay).convert('RGB')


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
    plt.close(fig)
    return base64.b64encode(buffer.getvalue()).decode('utf-8')


def process_contrast_image(
    file_stream,
    contrast_factor: float,
    add_timestamp: bool = False,
) -> dict:
    """
    Изменяет контраст изображения, при необходимости добавляет метку времени
    и формирует графики распределения цветов (RGB).
    """
    try:
        file_stream.seek(0)
        with Image.open(file_stream) as opened_img:
            if opened_img.format not in ALLOWED_IMAGE_FORMATS:
                raise InvalidImageError(
                    'Неподдерживаемый формат файла. Загрузите JPEG или PNG.'
                )
            original_img = opened_img.convert('RGB')
    except InvalidImageError:
        raise
    except (UnidentifiedImageError, OSError, ValueError) as exc:
        raise InvalidImageError(
            'Не удалось открыть изображение: файл повреждён или не является картинкой.'
        ) from exc

    enhancer = ImageEnhance.Contrast(original_img)
    processed_img = enhancer.enhance(contrast_factor)

    if add_timestamp:
        processed_img = _add_timestamp(processed_img)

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