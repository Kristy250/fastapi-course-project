"""Установщик кода лабораторной работы №2 (lab-02-database).

Запуск из корня проекта fastapi-course-project:

    python lab02_apply.py

Скрипт создаёт/перезаписывает файлы ЛР №2. Историю git он не трогает.
"""

import os

FILES = {}

FILES[".env.example"] = r'''DATABASE_URL=sqlite+aiosqlite:///./app.db
APP_DEBUG=true
'''

FILES["requirements.txt"] = r'''fastapi>=0.115
uvicorn[standard]>=0.30
sqlalchemy>=2.0
aiosqlite>=0.19
python-dotenv>=1.0
'''

FILES[".gitignore"] = r'''__pycache__/
*.pyc
.env
venv/
.venv/
*.sqlite3
*.db
uploads/
'''

FILES["app/core/config.py"] = r'''"""Настройки приложения. Значения берутся из переменных окружения (.env)."""

import os

from dotenv import load_dotenv

load_dotenv()

# По умолчанию — SQLite (файл app.db в корне проекта).
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite+aiosqlite:///./app.db")
APP_DEBUG = os.getenv("APP_DEBUG", "false").lower() == "true"
'''

FILES["app/db/base.py"] = r'''"""Базовый класс ORM-моделей SQLAlchemy."""

from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    """От него наследуются все модели проекта."""
'''

FILES["app/db/session.py"] = r'''"""Подключение к базе данных и выдача сессий для запросов."""

from collections.abc import AsyncIterator

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.core.config import DATABASE_URL
from app.db.base import Base

# Асинхронный движок: SQLite через aiosqlite
engine = create_async_engine(DATABASE_URL, echo=False)

# Фабрика сессий: одна сессия на один запрос
SessionLocal = async_sessionmaker(bind=engine, class_=AsyncSession, expire_on_commit=False)


async def get_session() -> AsyncIterator[AsyncSession]:
    """FastAPI-зависимость: выдаёт сессию БД на время одного запроса."""
    async with SessionLocal() as session:
        yield session
'''

FILES["app/models/__init__.py"] = r'''"""Все ORM-модели проекта. Импорт здесь нужен, чтобы SQLAlchemy видел модели."""

from app.models.task import Task  # noqa: F401
'''

FILES["app/models/task.py"] = r'''"""ORM-модель задачи: таблица tasks в базе данных."""

from datetime import datetime

from sqlalchemy import DateTime, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class Task(Base):
    """Задача в системе управления проектами."""

    __tablename__ = "tasks"

    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(String(200))
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(String(20), default="created")
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), onupdate=func.now()
    )

    def __repr__(self) -> str:
        return f"Task(id={self.id!r}, title={self.title!r}, status={self.status!r})"
'''

FILES["app/services/task_service.py"] = r'''"""Сервис задач: бизнес-логика CRUD поверх сессии базы данных."""

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.task import Task
from app.schemas.task import TaskCreate, TaskRead, TaskUpdate


def _to_read(task: Task) -> TaskRead:
    """Преобразует ORM-модель в Pydantic-схему ответа."""
    return TaskRead(id=task.id, title=task.title, description=task.description)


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
        task = Task(title=data.title, description=data.description)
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

FILES["app/api/deps.py"] = r'''"""Общие зависимости API."""

from typing import Annotated

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_session
from app.services.task_service import TaskService


async def get_task_service(
    session: Annotated[AsyncSession, Depends(get_session)],
) -> TaskService:
    """Зависимость: сервис задач поверх сессии БД текущего запроса."""
    return TaskService(session)
'''

FILES["app/api/v1/tasks.py"] = r'''from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Response, status

from app.api.deps import get_task_service
from app.schemas.task import TaskCreate, TaskRead, TaskUpdate
from app.services.task_service import TaskService

router = APIRouter(prefix="/tasks", tags=["tasks"])

TaskServiceDep = Annotated[TaskService, Depends(get_task_service)]


@router.get("", response_model=list[TaskRead])
async def list_tasks(service: TaskServiceDep) -> list[TaskRead]:
    return await service.list_tasks()


@router.get("/{task_id}", response_model=TaskRead)
async def get_task(task_id: int, service: TaskServiceDep) -> TaskRead:
    task = await service.get_task(task_id)
    if task is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Task not found")
    return task


@router.post("", response_model=TaskRead, status_code=status.HTTP_201_CREATED)
async def create_task(data: TaskCreate, service: TaskServiceDep) -> TaskRead:
    return await service.create_task(data)


@router.put("/{task_id}", response_model=TaskRead)
async def update_task(task_id: int, data: TaskUpdate, service: TaskServiceDep) -> TaskRead:
    task = await service.update_task(task_id, data)
    if task is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Task not found")
    return task


@router.delete("/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_task(task_id: int, service: TaskServiceDep) -> Response:
    if not await service.delete_task(task_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Task not found")
    return Response(status_code=status.HTTP_204_NO_CONTENT)
'''

FILES["app/main.py"] = r'''from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app import models  # noqa: F401 — импорт регистрирует ORM-модели у Base
from app.api.v1 import api_v1_router
from app.db.base import Base
from app.db.session import engine


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """При старте создаём таблицы по моделям.

    В лабораторной №3 это заменят миграции Alembic.
    """
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield
    await engine.dispose()


app = FastAPI(title="Task Manager API", lifespan=lifespan)


@app.get("/health", tags=["health"])
def health() -> dict[str, str]:
    """Проверка живости приложения."""
    return {"status": "ok"}


app.include_router(api_v1_router, prefix="/api/v1")
'''

FILES["README.md"] = r'''# Task Manager API

Учебный сквозной проект по дисциплине «Веб-программирование» на FastAPI.

## Что сделано в лабораторной №2

Подключена база данных (SQLite) через SQLAlchemy 2.0, хранилище в памяти из ЛР №1 удалено.

- Настройки вынесены в переменные окружения: `app/core/config.py` читает `.env`, образец — `.env.example`.
- Движок и сессии: `app/db/session.py` (async-движок, фабрика сессий, зависимость `get_session`).
- ORM-модель `Task` (таблица `tasks`): `app/models/task.py` — отделена от Pydantic-схем.
- Сервисный слой переведён на SQL: `app/services/task_service.py` работает через сессию БД.
- Зависимость `app/api/deps.py`: на каждый запрос создаётся своя сессия, сервис получает её автоматически.
- Таблицы создаются при старте приложения (в ЛР №3 их заменят миграции Alembic).
- Данные сохраняются между перезапусками сервера (проверено: после перезапуска задачи на месте).

## Запуск

```bash
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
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

## Что сделано в лабораторной №1

Создан базовый REST API для работы с задачами: каркас FastAPI, CRUD-маршруты, хранилище в памяти, проверка кодов ответов (200/201/204/404/422) в Swagger UI.
'''


def main() -> None:
    if not os.path.isdir("app"):
        raise SystemExit(
            "Ошибка: запусти скрипт из корня проекта fastapi-course-project "
            "(там, где находится папка app)."
        )
    for path, content in FILES.items():
        directory = os.path.dirname(path)
        if directory:
            os.makedirs(directory, exist_ok=True)
        with open(path, "w", encoding="utf-8", newline="\n") as f:
            f.write(content)
        print("записан:", path)
    print(f"\nГотово: {len(FILES)} файлов. Дальше: pip install -r requirements.txt")


if __name__ == "__main__":
    main()
