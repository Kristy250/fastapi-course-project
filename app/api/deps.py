"""Общие зависимости API: репозитории, сервисы и текущий пользователь.

Внедрение зависимостей (DI): FastAPI сам строит граф зависимостей.
Маршруты не создают ничего сами — они объявляют зависимости аннотациями:
сессия БД -> репозиторий -> сервис -> обработчик запроса.
"""

from typing import Annotated

import jwt
from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import ForbiddenError, UnauthorizedError
from app.core.security import decode_token
from app.db.session import get_session
from app.models.user import User
from app.repositories.attachments import AttachmentRepository
from app.repositories.comments import CommentRepository
from app.repositories.projects import ProjectRepository
from app.repositories.tasks import TaskRepository
from app.repositories.users import UserRepository
from app.services.attachment_service import AttachmentService
from app.services.auth_service import AuthService
from app.services.comment_service import CommentService
from app.services.project_service import ProjectService
from app.services.task_service import TaskService
from app.services.user_service import UserService

SessionDep = Annotated[AsyncSession, Depends(get_session)]

# Схема безопасности: в Swagger появляется кнопка Authorize,
# куда вставляется access-токен из POST /api/v1/auth/login
bearer_scheme = HTTPBearer(auto_error=False)

async def get_user_repository(session: SessionDep) -> UserRepository:
    """Зависимость: репозиторий пользователей поверх сессии БД."""
    return UserRepository(session)


UserRepositoryDep = Annotated[UserRepository, Depends(get_user_repository)]


def _unauthorized(message: str) -> UnauthorizedError:
    return UnauthorizedError(message)


async def get_current_user(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer_scheme)],
    repository: UserRepositoryDep,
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
    user = await repository.get(int(payload["sub"]))
    if user is None:
        raise _unauthorized("User no longer exists")
    return user


CurrentUserDep = Annotated[User, Depends(get_current_user)]


async def require_admin(user: CurrentUserDep) -> User:
    """Зависимость: доступ только для роли admin."""
    if user.role != "admin":
        raise ForbiddenError("Admin role required")
    return user


AdminUserDep = Annotated[User, Depends(require_admin)]

# --- Репозитории: зависимость строится от сессии текущего запроса ---


async def get_project_repository(session: SessionDep) -> ProjectRepository:
    return ProjectRepository(session)


async def get_task_repository(session: SessionDep) -> TaskRepository:
    return TaskRepository(session)


async def get_comment_repository(session: SessionDep) -> CommentRepository:
    return CommentRepository(session)


async def get_attachment_repository(session: SessionDep) -> AttachmentRepository:
    return AttachmentRepository(session)


UserRepositoryDep = Annotated[UserRepository, Depends(get_user_repository)]
ProjectRepositoryDep = Annotated[ProjectRepository, Depends(get_project_repository)]
TaskRepositoryDep = Annotated[TaskRepository, Depends(get_task_repository)]
CommentRepositoryDep = Annotated[CommentRepository, Depends(get_comment_repository)]
AttachmentRepositoryDep = Annotated[
    AttachmentRepository, Depends(get_attachment_repository)
]

# --- Сервисы: собираются из репозиториев ---


async def get_user_service(repository: UserRepositoryDep) -> UserService:
    """Зависимость: сервис пользователей поверх репозитория."""
    return UserService(repository)


async def get_auth_service() -> AuthService:
    """Сервис аутентификации: не зависит от БД."""
    return AuthService()


async def get_project_service(repository: ProjectRepositoryDep) -> ProjectService:
    """Зависимость: сервис проектов."""
    return ProjectService(repository)


async def get_task_service(
    repository: TaskRepositoryDep, projects: ProjectRepositoryDep
) -> TaskService:
    """Зависимость: сервис задач (нужен и репозиторий проектов)."""
    return TaskService(repository, projects)


async def get_comment_service(
    comments: CommentRepositoryDep, tasks: TaskRepositoryDep
) -> CommentService:
    """Зависимость: сервис комментариев."""
    return CommentService(comments, tasks)


async def get_attachment_service(
    attachments: AttachmentRepositoryDep,
    tasks: TaskRepositoryDep,
    projects: ProjectRepositoryDep,
) -> AttachmentService:
    """Зависимость: сервис вложений (файлы на диске + метаданные)."""
    return AttachmentService(attachments, tasks, projects)


UserServiceDep = Annotated[UserService, Depends(get_user_service)]
AuthServiceDep = Annotated[AuthService, Depends(get_auth_service)]
ProjectServiceDep = Annotated[ProjectService, Depends(get_project_service)]
TaskServiceDep = Annotated[TaskService, Depends(get_task_service)]
CommentServiceDep = Annotated[CommentService, Depends(get_comment_service)]
AttachmentServiceDep = Annotated[
    AttachmentService, Depends(get_attachment_service)
]
