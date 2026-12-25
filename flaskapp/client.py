import hashlib
import re
import sys
import requests

VERIFY_TOKEN = 'TUSUR-VINOKUROV-20261219-BA8D02FE'


def normalize_html(html: str) -> str:
    lines = [line.strip() for line in html.split('\n')]
    lines = [line for line in lines if line]
    lines = [re.sub(r'\s+', ' ', line) for line in lines]
    return '\n'.join(lines)


try:
    r = requests.get('http://127.0.0.1:5000/', timeout=10)
    print(f'GET / -> {r.status_code}')
    if r.status_code != 200 or 'Изменение контраста' not in r.text:
        print('Тест главной страницы не пройден!')
        sys.exit(1)

    rv = requests.get('http://127.0.0.1:5000/verify', timeout=10)
    print(f'GET /verify -> {rv.status_code}')
    expected_hash = hashlib.sha256(normalize_html(rv.text).encode('utf-8')).hexdigest()
    actual_hash = rv.headers.get('X-Verify-Hash', '')
    if rv.status_code != 200 or VERIFY_TOKEN not in rv.text or actual_hash != expected_hash:
        print('Тест эндпоинта /verify не пройден!')
        sys.exit(1)

    print('Все тесты успешно пройдены!')
except Exception as e:
    print(f'Ошибка подключения: {e}')
    sys.exit(1)