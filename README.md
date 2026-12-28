# Task Manager API

Учебный сквозной проект по дисциплине «Веб-программирование»: REST API «Система управления проектами и задачами». Поддерживает проекты с задачами, свободные задачи, метки (многие ко многим), комментарии и вложения на диске; аутентификация по JWT, роли admin и user; интеграционные тесты; контейнеризация; CI на GitHub Actions.

## Технологии

- Python 3.12, FastAPI, Pydantic (схемы и валидация), pydantic-settings (конфигурация)
- SQLAlchemy 2.0 (async) + Alembic (миграции)
- SQLite через aiosqlite (локально) / PostgreSQL через asyncpg (в Docker)
- JWT (PyJWT) + bcrypt (пароли)
- pytest + pytest-asyncio + httpx (интеграционные тесты), ruff (линтер)
- Docker + Docker Compose, GitHub Actions (CI)

## Требования к окружению

- Локально: Python 3.12+, pip (Windows: запуск из PowerShell в корне проекта).
- Через Docker: Docker Desktop (Windows — требует WSL2) или Docker Engine 24+.

## Установка и запуск локально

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

## Тесты

```bash
python -m pytest -v
```

62 интеграционных теста (auth, users, projects, tasks, comments, attachments) против отдельной базы test.db; основная база не затрагивается.

## Линтер

```bash
ruff check .
```

Конфигурация — ruff.toml (правила E/F/I, длина строки 120). CI (GitHub Actions, .github/workflows/ci.yml) на каждый push и pull request выполняет: lint (ruff) → тесты (pytest) → сборку Docker-образа; сборка запускается только если линтер и тесты прошли.

## Документация

- Swagger UI: http://127.0.0.1:8000/docs (автогенерация из FastAPI)
- OpenAPI JSON: http://127.0.0.1:8000/openapi.json

## Примеры запросов

В PowerShell вместо curl использовать Invoke-RestMethod или Git Bash.

```bash
# 1) Регистрация первого пользователя (получит роль admin)
curl -X POST http://127.0.0.1:8000/api/v1/auth/register \
  -H "Content-Type: application/json" \
  -d '{"username":"admin","email":"admin@example.com","password":"secret123"}'

# 2) Вход: ответ содержит access_token и refresh_token
curl -X POST http://127.0.0.1:8000/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username":"admin","password":"secret123"}'

# 3) Создание проекта (токен из шага 2)
curl -X POST http://127.0.0.1:8000/api/v1/projects \
  -H "Authorization: Bearer <ACCESS_TOKEN>" \
  -H "Content-Type: application/json" \
  -d '{"name":"Учебный проект"}'

# 4) Список задач с пагинацией, сортировкой и фильтром по метке
curl "http://127.0.0.1:8000/api/v1/tasks?page=1&size=10&sort_by=created_at&order=desc" \
  -H "Authorization: Bearer <ACCESS_TOKEN>"

# 5) Загрузка вложения к задаче
curl -X POST http://127.0.0.1:8000/api/v1/tasks/1/attachments \
  -H "Authorization: Bearer <ACCESS_TOKEN>" \
  -F "file=@otchet.txt"

# 6) Ошибка в едином формате
# GET http://127.0.0.1:8000/api/v1/tasks/99999 -> 404
# {"error":{"code":"not_found","message":"Task not found","details":{}}}
```

## Переменные окружения

| Переменная | Назначение | По умолчанию |
|---|---|---|
| DATABASE_URL | URL подключения к базе (SQLite или PostgreSQL) | sqlite+aiosqlite:///./app.db |
| APP_DEBUG | Режим отладки | false |
| SECRET_KEY | Секрет для подписи JWT (заменить в продакшене) | dev-secret-change-me-in-production |
| TOKEN_ALGORITHM | Алгоритм подписи токенов | HS256 |
| ACCESS_TOKEN_EXPIRE_MINUTES | Жизнь access-токена, минут | 30 |
| REFRESH_TOKEN_EXPIRE_DAYS | Жизнь refresh-токена, дней | 7 |
| MAX_FILE_SIZE_MB | Максимальный размер вложения, МиБ | 5 |
| LOG_LEVEL | Уровень логирования | INFO |
| UPLOAD_DIR / LOG_DIR | Папки файлов и логов | uploads / logs |
| POSTGRES_PASSWORD | Пароль БД в docker-compose (можно переопределить в .env) | task_pass |

## Деплой

Проект разворачивается на любой машине с Docker:

1. `git clone https://github.com/Kristy250/fastapi-course-project.git` и переход в каталог.
2. Создать `.env` рядом с docker-compose.yml: `SECRET_KEY=<длинная случайная строка>`, `POSTGRES_PASSWORD=<пароль базы>`.
3. `docker compose build` — сборка образа приложения.
4. `docker compose up -d` — подъём; миграции применяются автоматически при старте контейнера (`alembic upgrade head` в CMD Dockerfile).
5. Проверка: `curl http://<адрес-сервера>:8000/health` → `{"status": "ok"}`; логи — `docker compose logs -f api`.

Данные хранятся в томе pgdata и переживают перезапуск контейнеров. Файл .env в git не попадает (только .env.example) — секреты не утечут в репозиторий.

## Что сделано в лабораторной №10

Настроена автоматическая проверка и подготовлен деплой.

- CI: workflow .github/workflows/ci.yml (GitHub Actions). На каждый push и pull request выполняются два задания: lint-and-test (checkout → установка Python 3.12 с pip-кэшем → pip install -r requirements.txt → ruff check . → python -m pytest -v) и build (docker build образа task-manager-api:ci), причём build запускается только после зелёных линтера и тестов (needs).
- Линтер: ruff (конфигурация ruff.toml: правила E, F, I, длина строки 120, установщики labNN_apply.py исключены как не часть приложения).
- По замечаниям линтера приведён код: в ORM-моделях строки в аннотациях связей (Mapped["Task"] и т.п.) получили TYPE_CHECKING-импорты — имена теперь определены для линтера, а в рантайме ничего не изменилось; убраны неиспользуемые импорты (app/api/v1/users.py, app/db/session.py, tests/conftest.py).
- Документация: README приведён к требованиям — название, описание, технологии, окружение, установка, запуск, тесты, ссылка на документацию, примеры запросов, таблица переменных окружения, деплой.
- Деплой: описан в разделе «Деплой» (Docker Compose, .env.example готов, миграции применяются при старте контейнера — alembic upgrade head в CMD Dockerfile).
- В образе и CI секретов нет: .env не копируется в образ (.dockerignore), тесты работают на настройках по умолчанию.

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

## Что сделано в лабораторной №8

Код разделён на слои: маршруты -> сервисы -> репозитории -> модели.

- Репозитории (app/repositories/) — единственное место, где строятся SQL-запросы: BaseRepository с общими операциями (get, add, delete, commit) и пять конкретных — UserRepository, ProjectRepository, TaskRepository, CommentRepository, AttachmentRepository (жадная загрузка, пагинация, фильтры, метки).
- Сервисы (app/services/) работают только через репозитории и содержат бизнес-правила: владелец/админ, первый зарегистрированный — admin, удаление проекта с задачами — 409, проверки вложений, автор комментария — из токена.
- Сервисы не знают про HTTP: HTTPException заменён доменными исключениями из app/core/exceptions.py — NotFoundError (404), ForbiddenError (403), UnauthorizedError (401), ConflictError (409), ValidationError (422), PayloadTooLargeError (413); все — наследники AppError.
- Центральная обработка ошибок (app/core/error_handlers.py): любая ошибка приходит в едином формате: {"error": {"code": "not_found", "message": "Task not found", "details": {}}}.
- Обрабатываются три источника ошибок: доменные AppError; ошибки валидации Pydantic — code=validation_error, details это список {field, message}; стандартные HTTPException каркаса (маппинг статусов в коды).
- Внедрение зависимостей (DI): граф собирается в app/api/deps.py — сессия БД -> репозиторий -> сервис -> обработчик маршрута. Маршруты ничего не создают и не импортируют SQL.
- Логирование (app/core/logging.py): уровень задаётся LOG_LEVEL в .env; сервисы логируют события, обработчик ошибок пишет предупреждения для клиентских ошибок и error для серверных.
- Конфигурация переведена на pydantic-settings: класс Settings в app/core/config.py читает .env; переменные окружения приоритетнее файла .env — на этом держится тестовый лимит MAX_FILE_SIZE_MB=1 из conftest.
- Логика refresh-токенов вынесена из маршрута в AuthService: маршруты только валидируют вход, вызывают сервис и объявляют коды ответов.
- Миграций в ЛР №8 нет: структура базы не менялась. Все 62 теста из ЛР №7 остаются зелёными.

## Что сделано в лабораторной №7

Проект покрыт интеграционными тестами.

- Тестовый фреймворк: pytest + pytest-asyncio; запросы отправляет httpx.AsyncClient поверх ASGI-приложения (ASGITransport) — работают настоящие маршруты, но без сетевого сокета.
- Отдельная тестовая база test.db: зависимость get_session переопределена через app.dependency_overrides на сессию тестового движка — основная база app.db тесты не трогают.
- Перед каждым тестом фикстура clean_database (autouse) пересоздаёт все таблицы — каждый тест стартует с чистого окружения.
- Фикстуры: client (HTTP-клиент), admin_headers и user_headers (два пользователя с разными ролями и токенами), sample_task (проект и задача владельца).
- Всего 62 теста в шести файлах (test_auth, test_users, test_projects, test_tasks, test_comments, test_attachments).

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
