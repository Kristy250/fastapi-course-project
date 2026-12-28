"""Репозиторий пользователей: запросы к таблице users."""

from sqlalchemy import func, select

from app.models.user import User
from app.repositories.base import BaseRepository


class UserRepository(BaseRepository[User]):
    model = User

    async def get_by_username(self, username: str) -> User | None:
        stmt = select(User).where(User.username == username)
        return (await self._session.execute(stmt)).scalar_one_or_none()

    async def get_by_email(self, email: str) -> User | None:
        stmt = select(User).where(User.email == email)
        return (await self._session.execute(stmt)).scalar_one_or_none()

    async def exists_with(self, username: str, email: str) -> bool:
        """Есть ли пользователь с таким username или email."""
        stmt = select(User.id).where(
            (User.username == username) | (User.email == email)
        ).limit(1)
        return (await self._session.execute(stmt)).scalar_one_or_none() is not None

    async def list_all(self) -> list[User]:
        result = await self._session.execute(select(User).order_by(User.id))
        return list(result.scalars().all())

    async def count_all(self) -> int:
        """Число пользователей: первый зарегистрированный получает admin."""
        return await self._session.scalar(
            select(func.count()).select_from(User)
        ) or 0
