"""Установщик кода лабораторной работы №3 (lab-03-alembic).

Запуск из корня проекта fastapi-course-project:

    python lab03_apply.py          — базовый этап (Alembic + миграция 1 своими командами)
    python lab03_apply.py stage2   — второй этап (новые поля в модели перед миграцией 2)

Скрипт историю git не трогает.
"""

import os
import sys

FILES = {}

FILES["requirements.txt"] = r'''fastapi>=0.115
uvicorn[standard]>=0.30
sqlalchemy>=2.0
aiosqlite>=0.19
alembic>=1.13
python-dotenv>=1.0
'''

FILES["app/main.py"] = r'''from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app import models  # noqa: F401 — импорт регистрирует ORM-модели у Base
from app.api.v1 import api_v1_router
from app.db.session import engine


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """Схему базы данных создаёт и меняет Alembic: alembic upgrade head."""
    yield
    await engine.dispose()


app = FastAPI(title="Task Manager API", lifespan=lifespan)


@app.get("/health", tags=["health"])
def health() -> dict[str, str]:
    """Проверка живости приложения."""
    return {"status": "ok"}


app.include_router(api_v1_router, prefix="/api/v1")
'''

FILES["app/models/task.py"] = r'''"""ORM-модель задачи: таблица tasks в базе данных."""

from sqlalchemy import String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class Task(Base):
    """Задача в системе управления проектами."""

    __tablename__ = "tasks"

    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(String(200))
    description: Mapped[str | None] = mapped_column(Text, nullable=True)

    def __repr__(self) -> str:
        return f"Task(id={self.id!r}, title={self.title!r})"
'''

FILES["alembic.ini"] = r'''[alembic]
script_location = migrations
prepend_sys_path = .
; URL базы данных берётся из переменной окружения DATABASE_URL (migrations/env.py)

[loggers]
keys = root,sqlalchemy,alembic

[handlers]
keys = console

[formatters]
keys = generic

[logger_root]
level = WARNING
handlers = console
qualname =

[logger_sqlalchemy]
level = WARNING
handlers =
qualname = sqlalchemy.engine

[logger_alembic]
level = INFO
handlers =
qualname = alembic

[handler_console]
class = StreamHandler
args = (sys.stderr,)
level = NOTSET
formatter = generic

[formatter_generic]
format = %(levelname)-5.5s [%(name)s] %(message)s
datefmt = %H:%M:%S
'''

FILES["migrations/env.py"] = r'''"""Настройка Alembic: целевые модели и подключение к базе данных."""

import asyncio
from logging.config import fileConfig

from alembic import context
from sqlalchemy.ext.asyncio import create_async_engine

from app import models  # noqa: F401 — импорт регистрирует ORM-модели у Base
from app.core.config import DATABASE_URL
from app.db.base import Base

config = context.config
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

# Метаданные моделей: по ним Alembic автогенерирует миграции
target_metadata = Base.metadata


def run_migrations_offline() -> None:
    context.configure(url=DATABASE_URL, target_metadata=target_metadata, literal_binds=True)
    with context.begin_transaction():
        context.run_migrations()


def do_run_migrations(connection) -> None:
    context.configure(connection=connection, target_metadata=target_metadata)
    with context.begin_transaction():
        context.run_migrations()


async def run_migrations_online() -> None:
    engine = create_async_engine(DATABASE_URL)
    async with engine.connect() as connection:
        await connection.run_sync(do_run_migrations)
    await engine.dispose()


if context.is_offline_mode():
    run_migrations_offline()
else:
    asyncio.run(run_migrations_online())
'''

FILES["migrations/script.py.mako"] = r'''"""${message}

Revision ID: ${up_revision}
Revises: ${down_revision | comma,n}
Create Date: ${create_date}

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
${imports if imports else ""}

revision: str = ${repr(up_revision)}
down_revision: Union[str, None] = ${repr(down_revision)}
branch_labels: Union[str, Sequence[str], None] = ${repr(branch_labels)}
depends_on: Union[str, Sequence[str], None] = ${repr(depends_on)}


def upgrade() -> None:
    ${upgrades if upgrades else "pass"}


def downgrade() -> None:
    ${downgrades if downgrades else "pass"}
'''

FILES["README.md"] = r'''# Task Manager API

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
'''

FILES_STAGE2 = {}

FILES_STAGE2["app/models/task.py"] = r'''"""ORM-модель задачи: таблица tasks в базе данных."""

from datetime import datetime

from sqlalchemy import DateTime, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class Task(Base):
    """Задача в системе управления проектами."""

    __tablename__ = "tasks"

    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(String(200))
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(String(20), default="todo", server_default="todo")
    # Даты заполняет приложение: SQLite не умеет добавлять колонку с
    # неконстантным дефолтом (CURRENT_TIMESTAMP) через ALTER TABLE
    created_at: Mapped[datetime | None] = mapped_column(DateTime, default=datetime.now)
    updated_at: Mapped[datetime | None] = mapped_column(
        DateTime, default=datetime.now, onupdate=datetime.now
    )

    def __repr__(self) -> str:
        return f"Task(id={self.id!r}, title={self.title!r}, status={self.status!r})"
'''

FILES_STAGE2["app/schemas/task.py"] = r'''"""Pydantic-схемы задачи для входных и выходных данных API."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

TaskStatus = Literal["todo", "in_progress", "done", "archived"]


class TaskCreate(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    description: str | None = None
    status: TaskStatus = "todo"


class TaskUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=200)
    description: str | None = None
    status: TaskStatus | None = None


class TaskRead(BaseModel):
    id: int
    title: str
    description: str | None
    status: TaskStatus
    created_at: datetime | None = None
    updated_at: datetime | None = None
'''

FILES_STAGE2["app/services/task_service.py"] = r'''"""Сервис задач: бизнес-логика CRUD поверх сессии базы данных."""

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.task import Task
from app.schemas.task import TaskCreate, TaskRead, TaskUpdate


def _to_read(task: Task) -> TaskRead:
    """Преобразует ORM-модель в Pydantic-схему ответа."""
    return TaskRead(
        id=task.id,
        title=task.title,
        description=task.description,
        status=task.status,
        created_at=task.created_at,
        updated_at=task.updated_at,
    )


class TaskService:
    """Операции с задачами. Работает через сессию БД, полученную зависимостью."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def list_tasks(self) -> list[TaskRead]:
        result = await self._session.execute(select(Task).order_by(Task.id))
        return [_to_read(task) for task in result.scalars().all()]

    async def get_task(self, task_id: int) -> TaskRead | None:
        task = await self._session.get(Task, task_id)
        return _to_read(task) if task is not None else None

    async def create_task(self, data: TaskCreate) -> TaskRead:
        task = Task(title=data.title, description=data.description, status=data.status)
        self._session.add(task)
        await self._session.commit()
        await self._session.refresh(task)
        return _to_read(task)

    async def update_task(self, task_id: int, data: TaskUpdate) -> TaskRead | None:
        task = await self._session.get(Task, task_id)
        if task is None:
            return None
        for field, value in data.model_dump(exclude_unset=True).items():
            setattr(task, field, value)
        await self._session.commit()
        await self._session.refresh(task)
        return _to_read(task)

    async def delete_task(self, task_id: int) -> bool:
        task = await self._session.get(Task, task_id)
        if task is None:
            return False
        await self._session.delete(task)
        await self._session.commit()
        return True
'''


def write_files(files: dict[str, str]) -> None:
    for path, content in files.items():
        directory = os.path.dirname(path)
        if directory:
            os.makedirs(directory, exist_ok=True)
        with open(path, "w", encoding="utf-8", newline="\n") as f:
            f.write(content)
        print("записан:", path)


def main() -> None:
    if not os.path.isdir("app"):
        raise SystemExit(
            "Ошибка: запусти скрипт из корня проекта fastapi-course-project "
            "(там, где находится папка app)."
        )
    stage = sys.argv[1] if len(sys.argv) > 1 else "base"
    if stage == "base":
        os.makedirs(os.path.join("migrations", "versions"), exist_ok=True)
        with open(os.path.join("migrations", "versions", ".gitkeep"), "w") as f:
            f.write("")
        write_files(FILES)
        print("\nЭтап 1 готов. Дальше по инструкции: alembic revision --autogenerate ...")
    elif stage == "stage2":
        write_files(FILES_STAGE2)
        print("\nЭтап 2 готов: модель и схемы обновлены. Дальше: alembic revision --autogenerate ...")
    else:
        raise SystemExit("Неизвестный этап. Используй: python lab03_apply.py или python lab03_apply.py stage2")


if __name__ == "__main__":
    main()
