import os
from flask import Flask, render_template
from flask_wtf import FlaskForm, RecaptchaField
from flask_wtf.file import FileAllowed, FileField, FileRequired
from wtforms import FloatField, SubmitField
from wtforms.validators import InputRequired, NumberRange

from image_processor import process_contrast_image

app = Flask(__name__)

# Секретный ключ для защиты от CSRF-атак
app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', 'dev-secret-key-change-me')

# Ключи Google reCAPTCHA v2 (по умолчанию указаны официальные тестовые ключи Google;
# для публикации на сервере замените их на свои из https://www.google.com/recaptcha/admin)
app.config['RECAPTCHA_PUBLIC_KEY'] = os.environ.get(
    'RECAPTCHA_PUBLIC_KEY', '6LeIxAcTAAAAAJcZVRqyHh71UMIEGNQ_MXjiZKhI'
)
app.config['RECAPTCHA_PRIVATE_KEY'] = os.environ.get(
    'RECAPTCHA_PRIVATE_KEY', '6LeIxAcTAAAAAGG-vFI1TnRWxMZNFuojJ4WifJWe'
)
app.config['MAX_CONTENT_LENGTH'] = 10 * 1024 * 1024  # Ограничение размера файла: 10 МБ


class ContrastForm(FlaskForm):
    """Форма загрузки изображения, задания уровня контраста и прохождения капчи."""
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
    recaptcha = RecaptchaField()
    submit = SubmitField('Изменить контраст')


@app.route('/', methods=['GET', 'POST'])
def index():
    form = ContrastForm()
    result = None
    contrast_value = None

    if form.validate_on_submit():
        contrast_value = form.contrast.data
        result = process_contrast_image(form.upload.data.stream, contrast_value)

    return render_template(
        'index.html',
        form=form,
        result=result,
        contrast_value=contrast_value,
    )


if __name__ == '__main__':
    app.run(host='127.0.0.1', port=5000, debug=True)