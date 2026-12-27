"""Подключение к базе данных и выдача сессий для запросов."""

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
