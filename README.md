# Task Manager API

Учебный сквозной проект по дисциплине «Веб-программирование» на FastAPI.

## Что сделано в лабораторной №6

Добавлены вложения к задачам и фоновые задачи.

- Модель Attachment (таблица attachments, миграция «create attachments table»): в базе только метаданные — original_filename, file_path, content_type, size, task_id, user_id, created_at. Сами файлы хранятся в директории uploads/ — бинарники в БД не пишем.
- POST /api/v1/tasks/{task_id}/attachments — загрузка через UploadFile (multipart-форма, поле file). Файл сохраняется на диск под сгенерированным именем (uuid4 + расширение): оригинальное имя не попадает в файловую систему, это защита от path traversal.
- Проверки при загрузке: пустое имя или пустой файл — 422; опасные расширения (.exe, .bat, .sh и другие исполняемые) — 422; размер больше MAX_FILE_SIZE_MB (по умолчанию 5 МиБ, задаётся в .env) — 413.
- GET /api/v1/tasks/{task_id}/attachments — список вложений задачи (метаданные).
- GET /api/v1/attachments/{id} — скачивание файла: FileResponse отдаёт содержимое с оригинальным именем и content_type.
- DELETE /api/v1/attachments/{id} — удаляет запись из БД и физический файл с диска. Права: тот, кто загрузил файл, владелец проекта задачи или админ (403 иначе).
- Права на загрузку совпадают с правами на изменение задачи из ЛР №5: задача в проекте — владелец проекта или admin, свободная задача — любой аутентифицированный.
- Фоновая задача: после сохранения вложения BackgroundTasks в фоне дописывает событие в logs/uploads.log (время, пользователь, имя файла, размер). Ответ клиенту не ждёт этой записи — она выполняется после отправки ответа.
- python-multipart добавлен в requirements: без него FastAPI не принимает multipart-формы. Директории uploads/ и logs/ не попадают в git (.gitignore).

Как проверить в Swagger UI: у маршрута POST /tasks/{task_id}/attachments нажать Try it out, выбрать файл через Choose File, выполнить — 201 и метаданные. Скачивание — GET /api/v1/attachments/{id} (в Swagger кнопка Download).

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

После обновления кода:

```bash
alembic revision --autogenerate -m "create attachments table"
alembic upgrade head
```

## API (v1)

| Метод | Маршрут | Назначение |
|---|---|---|
| POST | /api/v1/auth/register | регистрация (201; первый пользователь — admin) |
| POST | /api/v1/auth/login | вход: access и refresh токены |
| POST | /api/v1/auth/refresh | обновление токенов |
| GET | /api/v1/users/me | свой профиль (нужен токен) |
| PUT | /api/v1/users/me | изменение своего профиля |
| GET | /api/v1/users | список пользователей |
| GET | /api/v1/users/{id} | пользователь по идентификатору |
| GET | /api/v1/projects | список проектов |
| POST | /api/v1/projects | создание проекта (владелец — из токена) |
| GET | /api/v1/projects/{id} | проект вместе с задачами |
| PUT | /api/v1/projects/{id} | обновление (владелец или админ, иначе 403) |
| DELETE | /api/v1/projects/{id} | удаление (владелец или админ; с задачами — 409) |
| POST | /api/v1/projects/{id}/tasks | создание задачи в проекте (201) |
| GET | /api/v1/tasks | список задач: пагинация, фильтрация, сортировка |
| GET | /api/v1/tasks/{id} | задача по идентификатору (с метками) |
| POST | /api/v1/tasks | создание задачи без проекта (201) |
| PUT | /api/v1/tasks/{id} | обновление (владелец проекта или админ) |
| DELETE | /api/v1/tasks/{id} | удаление (владелец проекта или админ) |
| POST | /api/v1/tasks/{id}/tags | привязка метки к задаче |
| POST | /api/v1/tasks/{id}/attachments | загрузка вложения к задаче (201) |
| GET | /api/v1/tasks/{id}/attachments | список вложений задачи |
| GET | /api/v1/attachments/{id} | скачивание файла вложения |
| DELETE | /api/v1/attachments/{id} | удаление вложения (204) |
| POST | /api/v1/tasks/{id}/comments | комментарий; автор — из токена (201) |
| GET | /api/v1/tasks/{id}/comments | комментарии задачи |

## Что сделано в лабораторной №5

Добавлены аутентификация (JWT) и авторизация по ролям.

- Пароли хранятся только в виде bcrypt-хэша (app/core/security.py): при регистрации hash_password считает хэш с солью, при входе verify_password сравнивает пароль с хэшем.
- JWT-токены подписываются секретом SECRET_KEY из .env (алгоритм HS256). Внутри токена: sub — id пользователя, type — access или refresh, iat и exp — время выпуска и срок жизни. Access живёт 30 минут, refresh — 7 дней.
- POST /api/v1/auth/register — регистрация (пароль от 6 символов; короткий пароль — 422, занятые username/email — 409). Первый зарегистрированный пользователь получает роль admin, остальные — user.
- POST /api/v1/auth/login — вход по username и паролю; неверные данные — 401. В ответе access_token, refresh_token, token_type.
- POST /api/v1/auth/refresh — обновляет пару токенов по refresh-токену; access-токен не подходит (401).
- GET /api/v1/users/me — свой профиль; PUT /api/v1/users/me — изменение username/email с проверкой уникальности (409 при занятых).
- Зависимость get_current_user (app/api/deps.py): читает заголовок Authorization: Bearer <token>, декодирует токен, проверяет подпись и срок жизни, загружает пользователя. Все маршруты, кроме /api/v1/auth/*, защищены: без токена — 401.
- Роли admin / manager / user и правила доступа: создание проекта — любой аутентифицированный (он же владелец); изменение и удаление проекта — владелец или admin (403 иначе); изменение и удаление задачи внутри проекта — владелец проекта или admin; свободные задачи вне проекта — любой аутентифицированный; автор комментария — текущий пользователь, поле user_id из тела больше не принимается.
- POST /api/v1/users заменён регистрацией /api/v1/auth/register: у пользователя теперь есть пароль.

## Что сделано в лабораторной №4

Расширена модель данных: добавлены сущности User, Project, Tag, Comment, между ними настроены связи.

- Связи: User 1—M Project (владелец), Project 1—M Task, Task 1—M Comment, User 1—M Comment, Task M—M Tag (промежуточная таблица task_tag).
- Миграция 3: создание таблиц users, projects, tags, task_tag, comments и поля project_id у tasks.
- Пагинация: GET /api/v1/tasks?page=1&size=10 возвращает {items, total, page, size, pages}.
- Сортировка: GET /api/v1/tasks?sort_by=created_at&order=desc (допустимые поля: id, title, status, created_at, updated_at).
- Фильтрация: по статусу (?status=in_progress), по проекту (?project_id=1), по метке (?tag=backend).
- Проблема N+1 решена жадной загрузкой (selectinload): метки задач, авторы комментариев и задачи проекта достаются одним дополнительным запросом, а не по запросу на каждый элемент.
- Задачи создаются в проекте: POST /api/v1/projects/{project_id}/tasks; удалить проект с задачами нельзя (409) — сначала нужно удалить задачи.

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
