# WishMap AI
Веб-сервис для создания карт желаний, визуализации целей с помощью ИИ и отслеживания первых шагов

## Установка и запуск
- Скопировать репозиторий на компьютер
- Развернуть виртуальное окружение: `py -m venv venv`
- Запустить виртуальное окружение: `venv\Scripts\activate` (на macOS/Linux: `source venv/bin/activate`)
- Подтянуть зависимости проекта: `pip install -r requirements.txt`
- Сделать файл `.env` в корневой папке на основе `.env.example` и прописать параметры:
  - Сгенерировать значение `SECRET_KEY` командой: `py -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"`
  - Для запуска на SQLite без PostgreSQL закомментировать или убрать строку `DB_NAME`
  - Чтобы получить токен GigaChat API (`GIGACHAT_CREDENTIALS`):
    - Войти на https://developers.sber.ru/ через Sber ID
    - Открыть новый проект GigaChat API
    - В разделе настроек API выпустить ключ авторизации и сразу скопировать его (повторный просмотр недоступен)
- Применить миграции к базе данных: `py manage.py migrate`
- Поднять локальный сервер разработки: `py manage.py runserver`
- Для входа в панель управления создать администратора: `py manage.py createsuperuser`