"""Общие зависимости API: сервисы и текущий пользователь."""

from typing import Annotated

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import decode_token
from app.db.session import get_session
from app.models.user import User
from app.services.attachment_service import AttachmentService
from app.services.comment_service import CommentService
from app.services.project_service import ProjectService
from app.services.task_service import TaskService
from app.services.user_service import UserService

SessionDep = Annotated[AsyncSession, Depends(get_session)]

# Схема безопасности: в Swagger появляется кнопка Authorize,
# куда вставляется access-токен из POST /api/v1/auth/login
bearer_scheme = HTTPBearer(auto_error=False)


def _unauthorized(detail: str) -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail=detail,
        headers={"WWW-Authenticate": "Bearer"},
    )


async def get_current_user(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer_scheme)],
    session: SessionDep,
) -> User:
    """Зависимость: аутентифицированный пользователь из access-токена.

    Проверяет заголовок Authorization: Bearer <token>, подпись и срок
    жизни токена, затем загружает пользователя из базы.
    """
    if credentials is None:
        raise _unauthorized("Not authenticated")
    try:
        payload = decode_token(credentials.credentials)
    except jwt.ExpiredSignatureError:
        raise _unauthorized("Token expired") from None
    except jwt.InvalidTokenError:
        raise _unauthorized("Invalid token") from None
    if payload.get("type") != "access":
        raise _unauthorized("Access token expected")
    user = await session.get(User, int(payload["sub"]))
    if user is None:
        raise _unauthorized("User no longer exists")
    return user


CurrentUserDep = Annotated[User, Depends(get_current_user)]


async def require_admin(user: CurrentUserDep) -> User:
    """Зависимость: доступ только для роли admin."""
    if user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, detail="Admin role required"
        )
    return user


AdminUserDep = Annotated[User, Depends(require_admin)]


async def get_task_service(session: SessionDep) -> TaskService:
    """Зависимость: сервис задач поверх сессии БД текущего запроса."""
    return TaskService(session)


async def get_user_service(session: SessionDep) -> UserService:
    """Зависимость: сервис пользователей."""
    return UserService(session)


async def get_project_service(session: SessionDep) -> ProjectService:
    """Зависимость: сервис проектов."""
    return ProjectService(session)


async def get_comment_service(session: SessionDep) -> CommentService:
    """Зависимость: сервис комментариев."""
    return CommentService(session)


async def get_attachment_service(session: SessionDep) -> AttachmentService:
    """Зависимость: сервис вложений."""
    return AttachmentService(session)
