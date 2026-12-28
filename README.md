# Task Manager API

Учебный сквозной проект по дисциплине «Веб-программирование» на FastAPI.

## Что сделано в лабораторной №9

Проект упакован в контейнеры и запускается через Docker Compose.

- Dockerfile: официальный образ python:3.12-slim; слой с зависимостями отделён от слоя с кодом (правки кода не заставляют pip качать пакеты заново); команда запуска — миграции, затем uvicorn на всех интерфейсах.
- .dockerignore: в образ не попадают venv, __pycache__, .git, локальные базы (*.db), logs/, uploads/, .env и тестовые артефакты.
- docker-compose.yml: два сервиса — api (сборка из Dockerfile, порт 8000) и db (postgres:16-alpine).
- Переменные окружения: DATABASE_URL и настройки приложения задаются в compose; пароль базы и SECRET_KEY можно переопределить через .env рядом с docker-compose.yml (внутри сети compose база доступна по имени сервиса db).
- Проброс портов: 8000:8000 для API, 5432:5432 для базы (для удобного подключения с хоста).
- Тома: pgdata для данных базы, uploads и logs для загруженных файлов и логов — данные переживают перезапуск и пересоздание контейнеров.
- Healthcheck: у db — pg_isready; api стартует только когда база готова (depends_on с условием service_healthy), у самого api — проверка /health.
- Миграции применяются автоматически при старте контейнера (alembic upgrade head перед uvicorn).
- Требования: пакет asyncpg добавлен в requirements.txt (драйвер PostgreSQL). Код приложения не изменился: подключение к базе определяется только переменной DATABASE_URL.
- Проверка сохранности данных: создать проект/задачу, выполнить docker compose down и docker compose up -d — данные на месте, потому что лежат в томе pgdata.
- Дополнительный сервис worker из методички не требуется: фоновые задачи (логирование загрузок) выполняются в процессе API через BackgroundTasks.

## Запуск без Docker

```bash
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
alembic upgrade head
python -m uvicorn app.main:app --reload
```

Swagger UI: http://127.0.0.1:8000/docs

## Запуск через Docker

```bash
docker compose build
docker compose up -d
```

Swagger UI: http://127.0.0.1:8000/docs

Полезные команды:

```bash
docker compose ps          # статус сервисов
docker compose logs -f api # логи приложения
docker compose down        # остановить (данные остаются в томах)
docker compose up -d       # запустить снова — данные на месте
docker compose down -v     # остановить И стереть тома (полный сброс)
```

Проверка сохранности данных: создайте проект и задачу, затем `docker compose down` и `docker compose up -d` — данные сохранились (том pgdata).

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

## Что сделано в лабораторной №8

Код разделён на слои: маршруты -> сервисы -> репозитории -> модели.

- Репозитории (app/repositories/) — единственное место, где строятся SQL-запросы: BaseRepository с общими операциями (get, add, delete, commit) и пять конкретных — UserRepository, ProjectRepository, TaskRepository, CommentRepository, AttachmentRepository (жадная загрузка, пагинация, фильтры, метки).
- Сервисы (app/services/) работают только через репозитории и содержат бизнес-правила: владелец/админ, первый зарегистрированный — admin, удаление проекта с задачами — 409, проверки вложений, автор комментария — из токена.
- Сервисы не знают про HTTP: HTTPException заменён доменными исключениями из app/core/exceptions.py — NotFoundError (404), ForbiddenError (403), UnauthorizedError (401), ConflictError (409), ValidationError (422), PayloadTooLargeError (413); все — наследники AppError.
- Центральная обработка ошибок (app/core/error_handlers.py): любая ошибка приходит в едином формате:

```json
{
  "error": {
    "code": "not_found",
    "message": "Task not found",
    "details": {}
  }
}
```

- Обрабатываются три источника ошибок: доменные AppError; ошибки валидации Pydantic — code=validation_error, details это список {field, message}; стандартные HTTPException каркаса (маппинг статусов в коды).
- Внедрение зависимостей (DI): граф собирается в app/api/deps.py — сессия БД -> репозиторий -> сервис -> обработчик маршрута. Маршруты ничего не создают и не импортируют SQL.
- Логирование (app/core/logging.py): уровень задаётся LOG_LEVEL в .env; сервисы логируют события (регистрация, вход, создание/удаление объектов, загрузка вложений), обработчик ошибок пишет предупреждения для клиентских ошибок и error для серверных.
- Конфигурация переведена на pydantic-settings: класс Settings в app/core/config.py читает .env; переменные окружения приоритетнее файла .env — на этом держится тестовый лимит MAX_FILE_SIZE_MB=1 из conftest.
- python-dotenv удалён из зависимостей: pydantic-settings сам читает .env.
- Логика refresh-токенов вынесена из маршрута в AuthService: маршруты только валидируют вход, вызывают сервис и объявляют коды ответов.
- Миграций в ЛР №8 нет: структура базы не менялась. Все 62 теста из ЛР №7 остаются зелёными.

## Что сделано в лабораторной №7

Проект покрыт интеграционными тестами.

- Тестовый фреймворк: pytest + pytest-asyncio; запросы отправляет httpx.AsyncClient поверх ASGI-приложения (ASGITransport) — работают настоящие маршруты, но без сетевого сокета.
- Отдельная тестовая база test.db: зависимость get_session переопределена через app.dependency_overrides на сессию тестового движка — основная база app.db тесты не трогают.
- Перед каждым тестом фикстура clean_database (autouse) пересоздаёт все таблицы — каждый тест стартует с чистого окружения.
- Фикстуры: client (HTTP-клиент), admin_headers и user_headers (два пользователя с разными ролями и токенами), sample_task (проект и задача владельца).
- Всего 62 теста в шести файлах (test_auth, test_users, test_projects, test_tasks, test_comments, test_attachments).
- Запуск: `python -m pytest -v` — все тесты зелёные (62 passed).

## Что сделано в лабораторной №6

Добавлены вложения к задачам и фоновые задачи.

- Модель Attachment (таблица attachments): в базе только метаданные, сами файлы хранятся в директории uploads/ — бинарники в БД не пишем.
- POST /api/v1/tasks/{task_id}/attachments — загрузка через UploadFile; файл сохраняется под сгенерированным именем (uuid4 + расширение) — защита от path traversal.
- Проверки при загрузке: пустое имя или пустой файл — 422; опасные расширения (.exe, .bat, .sh и другие исполняемые) — 422; размер больше MAX_FILE_SIZE_MB — 413.
- GET /api/v1/attachments/{id} — скачивание файла с оригинальным именем и content_type.
- DELETE /api/v1/attachments/{id} — удаляет запись из БД и физический файл. Права: загрузивший файл, владелец проекта задачи или админ.
- Фоновая задача BackgroundTasks после сохранения дописывает событие в logs/uploads.log — ответ клиенту её не ждёт.

## Что сделано в лабораторной №5

Добавлены аутентификация (JWT) и авторизация по ролям.

- Пароли хранятся только в виде bcrypt-хэша; JWT подписывается секретом SECRET_KEY из .env (HS256): sub, type (access/refresh), iat, exp. Access живёт 30 минут, refresh — 7 дней.
- POST /api/v1/auth/register — регистрация (короткий пароль — 422, занятые username/email — 409); первый пользователь получает роль admin.
- POST /api/v1/auth/login — вход, в ответе пара токенов; неверные данные — 401. POST /api/v1/auth/refresh — обновляет пару по refresh-токену.
- Зависимость get_current_user защищает все маршруты, кроме /api/v1/auth/*: без токена — 401.
- Права: изменение и удаление проекта — владелец или admin (403); задачи в проекте — владелец проекта или admin; свободные задачи — любой аутентифицированный; автор комментария — из токена.

## Что сделано в лабораторной №4

Расширена модель данных: добавлены сущности User, Project, Tag, Comment, между ними настроены связи.

- Связи: User 1—M Project (владелец), Project 1—M Task, Task 1—M Comment, User 1—M Comment, Task M—M Tag (промежуточная таблица task_tag).
- Миграция 3: создание таблиц users, projects, tags, task_tag, comments и поля project_id у tasks.
- Пагинация: GET /api/v1/tasks?page=1&size=10 возвращает {items, total, page, size, pages}.
- Сортировка: GET /api/v1/tasks?sort_by=created_at&order=desc.
- Фильтрация: по статусу, по проекту (?project_id=1), по метке (?tag=backend).
- Проблема N+1 решена жадной загрузкой (selectinload).
- Удалить проект с задачами нельзя (409) — сначала нужно удалить задачи.

## Что сделано в лабораторной №3

Подключён Alembic: структура базы данных теперь меняется только миграциями.

- Конфигурация в alembic.ini, подключение — migrations/env.py (асинхронный движок, URL из настроек).
- Миграция 1: таблица tasks; миграция 2: поля status, created_at, updated_at.
- Автосоздание таблиц при старте убрано: схему создаёт alembic upgrade head.

## Что сделано в лабораторной №2

Подключена база данных (SQLite) через SQLAlchemy 2.0, хранилище в памяти из ЛР №1 удалено.

## Что сделано в лабораторной №1

Создан базовый REST API для работы с задачами: каркас FastAPI, CRUD-маршруты, хранилище в памяти, проверка кодов ответов (200/201/204/404/422) в Swagger UI.
