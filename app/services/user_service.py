"""Сервис пользователей: бизнес-правила регистрации и профиля.

Сервис работает через репозиторий и не знает про HTTP: ошибки —
исключения из app/core/exceptions.py.
"""

import logging

from app.core.exceptions import ConflictError, NotFoundError, UnauthorizedError
from app.core.security import hash_password, verify_password
from app.models.user import User
from app.repositories.users import UserRepository
from app.schemas.user import UserRead, UserRegister, UserUpdateMe

logger = logging.getLogger("app.services.users")


def user_to_read(user: User) -> UserRead:
    return UserRead(
        id=user.id,
        username=user.username,
        email=user.email,
        role=user.role,
        created_at=user.created_at,
    )


class UserService:
    def __init__(self, repository: UserRepository) -> None:
        self.repository = repository

    async def register_user(self, data: UserRegister) -> UserRead:
        """Регистрация: занятые username/email — 409; первый — admin."""
        if await self.repository.exists_with(data.username, data.email):
            logger.warning("Registration conflict: username=%s", data.username)
            raise ConflictError("Username or email already taken")
        is_first = await self.repository.count_all() == 0
        user = User(
            username=data.username,
            email=data.email,
            password_hash=hash_password(data.password),
            role="admin" if is_first else "user",
        )
        user = await self.repository.add(user)
        logger.info(
            "User registered: id=%s username=%s role=%s",
            user.id, user.username, user.role,
        )
        return user_to_read(user)

    async def authenticate(self, username: str, password: str) -> User:
        """Вход: возвращает пользователя или 401."""
        user = await self.repository.get_by_username(username)
        if (
            user is None
            or user.password_hash is None
            or not verify_password(password, user.password_hash)
        ):
            logger.warning("Failed login: username=%s", username)
            raise UnauthorizedError("Invalid username or password")
        logger.info("Login ok: username=%s", username)
        return user

    async def update_me(self, user: User, data: UserUpdateMe) -> UserRead:
        """Изменение профиля с проверкой уникальности username/email (409)."""
        updates = data.model_dump(exclude_unset=True)
        if "username" in updates and updates["username"] != user.username:
            if await self.repository.get_by_username(updates["username"]) is not None:
                raise ConflictError("Username already taken")
            user.username = updates["username"]
        if "email" in updates and updates["email"] != user.email:
            if await self.repository.get_by_email(updates["email"]) is not None:
                raise ConflictError("Email already taken")
            user.email = updates["email"]
        await self.repository.commit()
        await self.repository.refresh(user)
        return user_to_read(user)

    async def list_users(self) -> list[UserRead]:
        return [user_to_read(u) for u in await self.repository.list_all()]

    async def get_user(self, user_id: int) -> UserRead:
        user = await self.repository.get(user_id)
        if user is None:
            raise NotFoundError("User not found")
        return user_to_read(user)
