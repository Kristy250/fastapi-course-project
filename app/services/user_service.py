"""Сервис пользователей."""

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user import User
from app.schemas.user import UserCreate, UserRead


def _to_read(user: User) -> UserRead:
    return UserRead(
        id=user.id,
        username=user.username,
        email=user.email,
        created_at=user.created_at,
    )


class UserService:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def list_users(self) -> list[UserRead]:
        result = await self._session.execute(select(User).order_by(User.id))
        return [_to_read(user) for user in result.scalars().all()]

    async def get_user(self, user_id: int) -> UserRead:
        user = await self._session.get(User, user_id)
        if user is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="User not found"
            )
        return _to_read(user)

    async def create_user(self, data: UserCreate) -> UserRead:
        # Проверяем уникальность логина и почты до вставки
        # (иначе SQLAlchemy выбросит IntegrityError — это 500)
        stmt = select(User).where(
            (User.username == data.username) | (User.email == data.email)
        )
        existing = (await self._session.execute(stmt)).scalar_one_or_none()
        if existing is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Username or email already taken",
            )
        user = User(username=data.username, email=data.email)
        self._session.add(user)
        await self._session.commit()
        await self._session.refresh(user)
        return _to_read(user)
