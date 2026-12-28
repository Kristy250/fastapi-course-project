"""Сервис пользователей: регистрация, вход, профиль."""

from fastapi import HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import hash_password, verify_password
from app.models.user import User
from app.schemas.user import UserRead, UserRegister, UserUpdateMe


def user_to_read(user: User) -> UserRead:
    return UserRead(
        id=user.id,
        username=user.username,
        email=user.email,
        role=user.role,
        created_at=user.created_at,
    )


class UserService:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def list_users(self) -> list[UserRead]:
        result = await self._session.execute(select(User).order_by(User.id))
        return [user_to_read(user) for user in result.scalars().all()]

    async def get_user(self, user_id: int) -> UserRead:
        user = await self._session.get(User, user_id)
        if user is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="User not found"
            )
        return user_to_read(user)

    async def register_user(self, data: UserRegister) -> UserRead:
        """Регистрация: проверка уникальности, bcrypt-хэш пароля, роль.

        Первый зарегистрированный пользователь получает роль admin,
        остальные — user: иначе роль admin некому было бы выдать.
        """
        stmt = select(User).where(
            (User.username == data.username) | (User.email == data.email)
        )
        existing = (await self._session.execute(stmt)).scalar_one_or_none()
        if existing is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Username or email already taken",
            )
        total = await self._session.scalar(select(func.count()).select_from(User))
        role = "admin" if (total or 0) == 0 else "user"
        user = User(
            username=data.username,
            email=data.email,
            password_hash=hash_password(data.password),
            role=role,
        )
        self._session.add(user)
        await self._session.commit()
        await self._session.refresh(user)
        return user_to_read(user)

    async def authenticate(self, username: str, password: str) -> User:
        """Проверяет логин и пароль; при неудаче — 401."""
        stmt = select(User).where(User.username == username)
        user = (await self._session.execute(stmt)).scalar_one_or_none()
        # У пользователей из прошлых лаб пароля нет (password_hash null),
        # для них вход остаётся невозможным
        if user is None or not user.password_hash or not verify_password(
            password, user.password_hash
        ):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid username or password",
            )
        return user

    async def update_me(self, user: User, data: UserUpdateMe) -> UserRead:
        """Изменение своего профиля с проверкой уникальности."""
        changes = data.model_dump(exclude_unset=True, exclude_none=True)
        if not changes:
            return user_to_read(user)
        if "username" in changes and changes["username"] != user.username:
            taken = (
                await self._session.execute(
                    select(User).where(User.username == changes["username"])
                )
            ).scalar_one_or_none()
            if taken is not None:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT, detail="Username already taken"
                )
        if "email" in changes and changes["email"] != user.email:
            taken = (
                await self._session.execute(
                    select(User).where(User.email == changes["email"])
                )
            ).scalar_one_or_none()
            if taken is not None:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT, detail="Email already taken"
                )
        for field, value in changes.items():
            setattr(user, field, value)
        await self._session.commit()
        await self._session.refresh(user)
        return user_to_read(user)
