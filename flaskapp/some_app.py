import hashlib
import logging
import os
import re
import secrets
from datetime import date

from flask import Flask, make_response, render_template
from flask_wtf import FlaskForm, RecaptchaField
from flask_wtf.file import FileAllowed, FileField, FileRequired
from wtforms import BooleanField, FloatField, SubmitField
from wtforms.validators import InputRequired, NumberRange, ValidationError

from image_processor import (
    InvalidImageError,
    process_contrast_image,
    validate_image_stream,
)

app = Flask(__name__)

# Токен верификации развёртывания
VERIFY_TOKEN = 'TUSUR-VINOKUROV-20261219-BA8D02FE'

# Секретный ключ для CSRF-защиты: читается из переменных окружения;
# при отсутствии генерируется криптостойкий случайный ключ вместо предсказуемой строки
secret_key = os.environ.get('SECRET_KEY')
if not secret_key:
    secret_key = secrets.token_hex(32)
    logging.warning(
        'Переменная окружения SECRET_KEY не задана; сгенерирован временный случайный ключ.'
    )
app.config['SECRET_KEY'] = secret_key

# Ключи Google reCAPTCHA v2 считываются исключительно из переменных окружения
app.config['RECAPTCHA_PUBLIC_KEY'] = os.environ.get('RECAPTCHA_PUBLIC_KEY', '')
app.config['RECAPTCHA_PRIVATE_KEY'] = os.environ.get('RECAPTCHA_PRIVATE_KEY', '')
if not app.config['RECAPTCHA_PUBLIC_KEY'] or not app.config['RECAPTCHA_PRIVATE_KEY']:
    logging.warning(
        'Ключи RECAPTCHA_PUBLIC_KEY / RECAPTCHA_PRIVATE_KEY не заданы в переменных окружения.'
    )

app.config['MAX_CONTENT_LENGTH'] = 10 * 1024 * 1024  # Ограничение размера файла: 10 МБ


class ContrastForm(FlaskForm):
    """Форма загрузки изображения, задания контраста, метки времени и прохождения капчи."""

    upload = FileField(
        'Выберите изображение (JPG, PNG)',
        validators=[
            FileRequired(message='Загрузите файл изображения.'),
            FileAllowed(['jpg', 'jpeg', 'png'], 'Допускаются только файлы JPG, JPEG и PNG!'),
        ],
    )
    contrast = FloatField(
        'Уровень контраста (1.0 — исходный, <1.0 — меньше, >1.0 — больше)',
        default=1.5,
        validators=[
            InputRequired(message='Укажите числовое значение контраста.'),
            NumberRange(min=0.0, max=10.0, message='Значение должно быть от 0.0 до 10.0.'),
        ],
    )
    add_timestamp = BooleanField(
        'Добавить метку времени (дата и время создания)',
        default=False,
    )
    recaptcha = RecaptchaField()
    submit = SubmitField('Изменить контраст')

    def validate_upload(self, field):
        """Дополнительная проверка реального содержимого файла изображения."""
        if field.data and field.data.stream:
            try:
                validate_image_stream(field.data.stream)
            except InvalidImageError as exc:
                raise ValidationError(str(exc)) from exc


def normalize_html(html: str) -> str:
    """Приводит HTML к каноническому виду для вычисления SHA-256 хэша."""
    lines = [line.strip() for line in html.split('\n')]
    lines = [line for line in lines if line]
    lines = [re.sub(r'\s+', ' ', line) for line in lines]
    return '\n'.join(lines)


@app.route('/', methods=['GET', 'POST'])
def index():
    form = ContrastForm()
    result = None
    contrast_value = None

    if form.validate_on_submit():
        contrast_value = form.contrast.data
        try:
            result = process_contrast_image(
                form.upload.data.stream,
                contrast_value,
                add_timestamp=form.add_timestamp.data,
            )
        except InvalidImageError as exc:
            form.upload.errors.append(str(exc))

    return render_template(
        'index.html',
        form=form,
        result=result,
        contrast_value=contrast_value,
    )


@app.route('/verify')
def verify():
    """Эндпоинт верификации развёртывания с SHA-256 хэшем в заголовке X-Verify-Hash."""
    today = date.today().isoformat()
    html = f"""<!doctype html>
<html lang="ru">
<head>
<meta charset="utf-8">
<title>Verification</title>
</head>
<body>
<h1>Verification</h1>
<p>Token: {VERIFY_TOKEN}</p>
<p>Date: {today}</p>
</body>
</html>"""
    normalized = normalize_html(html)
    body_hash = hashlib.sha256(normalized.encode('utf-8')).hexdigest()
    response = make_response(html)
    response.headers['X-Verify-Hash'] = body_hash
    return response


if __name__ == '__main__':
    # Встроенный сервер Flask используется только для локальной отладки;
    # в production-среде (Render / CI) запуск выполняется через WSGI-сервер Gunicorn (wsgi:app).
    debug_mode = os.environ.get('FLASK_DEBUG', '0').lower() in ('1', 'true', 'yes')
    app.run(host='127.0.0.1', port=5000, debug=debug_mode)