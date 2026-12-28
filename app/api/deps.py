"""Общие зависимости API."""

from typing import Annotated

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_session
from app.services.comment_service import CommentService
from app.services.project_service import ProjectService
from app.services.task_service import TaskService
from app.services.user_service import UserService

SessionDep = Annotated[AsyncSession, Depends(get_session)]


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
