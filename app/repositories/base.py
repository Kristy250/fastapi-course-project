"""Базовый репозиторий: общие CRUD-операции поверх сессии БД."""

from typing import Generic, TypeVar

from sqlalchemy.ext.asyncio import AsyncSession

ModelT = TypeVar("ModelT")


class BaseRepository(Generic[ModelT]):
    """Репозиторий одной ORM-модели.

    Сессию получает зависимостью (одна на запрос); конкретные
    репозитории указывают модель и добавляют свои запросы.
    """

    model: type[ModelT]

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get(self, object_id: int) -> ModelT | None:
        """Объект по идентификатору или None."""
        return await self._session.get(self.model, object_id)

    async def add(self, obj: ModelT) -> ModelT:
        """Добавляет объект, коммитит и возвращает с обновлёнными полями."""
        self._session.add(obj)
        await self._session.commit()
        await self._session.refresh(obj)
        return obj

    async def delete(self, obj: ModelT) -> None:
        """Удаляет объект и коммитит (каскады сработают на уровне ORM)."""
        await self._session.delete(obj)
        await self._session.commit()

    async def commit(self) -> None:
        await self._session.commit()

    async def refresh(self, obj: ModelT) -> None:
        await self._session.refresh(obj)
