import sys
import requests

try:
    r = requests.get('http://127.0.0.1:5000/', timeout=10)
    print(f'Status code: {r.status_code}')
    if r.status_code != 200 or 'Изменение контраста' not in r.text:
        print('Тест не пройден!')
        sys.exit(1)
    print('Тест успешно пройден!')
except Exception as e:
    print(f'Ошибка подключения: {e}')
    sys.exit(1)