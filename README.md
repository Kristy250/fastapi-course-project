# Task Manager API

Учебный сквозной проект по дисциплине «Веб-программирование» на FastAPI.

## Что сделано в лабораторной №3

Подключён Alembic: структура базы данных теперь меняется только миграциями, вручную схему не трогаем.

- Alembic инициализирован, конфигурация в `alembic.ini`, подключение — `migrations/env.py` (асинхронный движок, URL из переменной окружения `DATABASE_URL`).
- Миграция 1: создание таблицы `tasks` (id, title, description).
- Миграция 2: добавлены поля `status` (todo / in_progress / done / archived), `created_at`, `updated_at`.
- Автосоздание таблиц при старте приложения убрано: схему создаёт команда `alembic upgrade head`.
- Откат проверен: `alembic downgrade -1` убирает добавленные поля, повторный `upgrade head` возвращает их.

Перед первым запуском выполнить: `alembic upgrade head`.

## Запуск

```bash
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
alembic upgrade head
python -m uvicorn app.main:app --reload
```

Swagger UI: http://127.0.0.1:8000/docs

## API (v1)

| Метод | Маршрут | Назначение |
|---|---|---|
| GET | /api/v1/tasks | список задач |
| GET | /api/v1/tasks/{id} | задача по идентификатору |
| POST | /api/v1/tasks | создание задачи (201) |
| PUT | /api/v1/tasks/{id} | обновление задачи |
| DELETE | /api/v1/tasks/{id} | удаление задачи (204) |

## Что сделано в лабораторной №2

Подключена база данных (SQLite) через SQLAlchemy 2.0, хранилище в памяти из ЛР №1 удалено.

## Что сделано в лабораторной №1

Создан базовый REST API для работы с задачами: каркас FastAPI, CRUD-маршруты, хранилище в памяти, проверка кодов ответов (200/201/204/404/422) в Swagger UI.
