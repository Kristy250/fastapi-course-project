from collections.abc import AsyncIterator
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
