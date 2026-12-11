# TeamFinder

TeamFinder на Django и PostgreSQL предназначен для публикации pet-проектов и поиска участников. Реализован вариант 1 с личным избранным и четырьмя фильтрами каталога пользователей.

Автор: Ашрапов Тимур Далерович ([WhiteZirael](https://github.com/WhiteZirael)).

## Структура

`users/` содержит профили, авторизацию и каталог пользователей. `projects/` содержит проекты, участие, избранное и команду `seed_demo`. В `team_finder/` находятся настройки, корневые маршруты и тесты. Интерфейс находится в `templates_var1/` и `static/`.

## Запуск

Требуются Python 3.10 или новее и Docker Compose. PostgreSQL 16 работает в контейнере, Django запускается на хосте.

Подготовка в PowerShell из корня проекта.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env_example .env
```

На Linux и macOS используйте `cp .env_example .env` и `.venv/bin/python` вместо пути к Python для Windows.

В `.env` задайте значения `DJANGO_SECRET_KEY`, `POSTGRES_PASSWORD` и `DEMO_ADMIN_PASSWORD`. Для каждого значения выполните команду отдельно. `DEMO_ADMIN_EMAIL` задаёт адрес локального суперпользователя. Для разработки используйте `DJANGO_DEBUG=True`.

```powershell
.\.venv\Scripts\python.exe -c "from secrets import token_urlsafe; print(token_urlsafe(48))"
```

По умолчанию база доступна на `127.0.0.1:5432`. При занятом порте измените `POSTGRES_PORT` в `.env`. Compose использует его для публикации порта, Django для подключения к базе.

```powershell
docker compose up -d --wait db
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py seed_demo
.\.venv\Scripts\python.exe manage.py runserver
```

Приложение доступно по адресу [http://127.0.0.1:8000/](http://127.0.0.1:8000/), админка по адресу [http://127.0.0.1:8000/admin/](http://127.0.0.1:8000/admin/). Обычный демоаккаунт: `maria@yandex.ru` / `password`. Для входа в админку используйте `DEMO_ADMIN_EMAIL` и `DEMO_ADMIN_PASSWORD` из `.env`. Повторный запуск `seed_demo` восстанавливает недостающие демозаписи и связи.

Для остановки сервера нажмите Ctrl+C. PostgreSQL можно остановить командой `docker compose stop db`. При `docker compose down` том `postgres_data` сохраняется. Аватары хранятся в `media/avatars/`.

## Проверка

Тесты используют отдельную базу на запущенном PostgreSQL.

```powershell
.\.venv\Scripts\python.exe manage.py check
.\.venv\Scripts\python.exe manage.py makemigrations --check --dry-run
.\.venv\Scripts\python.exe manage.py test
.\.venv\Scripts\python.exe -m pip install pycodestyle
.\.venv\Scripts\python.exe -m pycodestyle --max-line-length=100 manage.py team_finder users projects
```
