# Task Manager API

Учебный сквозной проект по дисциплине «Веб-программирование» на FastAPI.

## Что сделано в лабораторной №4

Расширена модель данных: добавлены сущности User, Project, Tag, Comment, между ними настроены связи.

- Связи: User 1—M Project (владелец), Project 1—M Task, Task 1—M Comment, User 1—M Comment, Task M—M Tag (промежуточная таблица task_tag).
- Миграция 3: создание таблиц users, projects, tags, task_tag, comments и поля project_id у tasks.
- Пагинация: GET /api/v1/tasks?page=1&size=10 возвращает {items, total, page, size, pages}.
- Сортировка: GET /api/v1/tasks?sort_by=created_at&order=desc (допустимые поля: id, title, status, created_at, updated_at).
- Фильтрация: по статусу (?status=in_progress), по проекту (?project_id=1), по метке (?tag=backend).
- Проблема N+1 решена жадной загрузкой (selectinload): метки задач, авторы комментариев и задачи проекта достаются одним дополнительным запросом, а не по запросу на каждый элемент.
- Задачи создаются в проекте: POST /api/v1/projects/{project_id}/tasks; удалить проект с задачами нельзя (409) — сначала нужно удалить задачи.
- Пользователи пока создаются простым POST /api/v1/users (без пароля): аутентификация появится в ЛР №5, а user_id в комментариях заменит текущий пользователь из токена.

После обновления кода:

```bash
alembic revision --autogenerate -m "add users projects tags and comments"
alembic upgrade head
```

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
| GET | /api/v1/users | список пользователей |
| POST | /api/v1/users | создание пользователя (201) |
| GET | /api/v1/users/{id} | пользователь по идентификатору |
| GET | /api/v1/projects | список проектов |
| POST | /api/v1/projects | создание проекта (201) |
| GET | /api/v1/projects/{id} | проект вместе с задачами |
| PUT | /api/v1/projects/{id} | обновление проекта |
| DELETE | /api/v1/projects/{id} | удаление проекта (204; с задачами — 409) |
| POST | /api/v1/projects/{id}/tasks | создание задачи в проекте (201) |
| GET | /api/v1/tasks | список задач: пагинация, фильтрация, сортировка |
| GET | /api/v1/tasks/{id} | задача по идентификатору (с метками) |
| POST | /api/v1/tasks | создание задачи без проекта (201) |
| PUT | /api/v1/tasks/{id} | обновление задачи |
| DELETE | /api/v1/tasks/{id} | удаление задачи (204) |
| POST | /api/v1/tasks/{id}/tags | привязка метки к задаче |
| POST | /api/v1/tasks/{id}/comments | создание комментария (201) |
| GET | /api/v1/tasks/{id}/comments | комментарии задачи |

## Что сделано в лабораторной №3

Подключён Alembic: структура базы данных теперь меняется только миграциями, вручную схему не трогаем.

- Alembic инициализирован, конфигурация в `alembic.ini`, подключение — `migrations/env.py` (асинхронный движок, URL из переменной окружения `DATABASE_URL`).
- Миграция 1: создание таблицы `tasks` (id, title, description).
- Миграция 2: добавлены поля `status` (todo / in_progress / done / archived), `created_at`, `updated_at`.
- Автосоздание таблиц при старте приложения убрано: схему создаёт команда `alembic upgrade head`.
- Откат проверен: `alembic downgrade -1` убирает добавленные поля, повторный `upgrade head` возвращает их.

## Что сделано в лабораторной №2

Подключена база данных (SQLite) через SQLAlchemy 2.0, хранилище в памяти из ЛР №1 удалено.

## Что сделано в лабораторной №1

Создан базовый REST API для работы с задачами: каркас FastAPI, CRUD-маршруты, хранилище в памяти, проверка кодов ответов (200/201/204/404/422) в Swagger UI.
