"""Общие зависимости API."""

from typing import Annotated

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_session
from app.services.task_service import TaskService


async def get_task_service(
    session: Annotated[AsyncSession, Depends(get_session)],
) -> TaskService:
    """Зависимость: сервис задач поверх сессии БД текущего запроса."""
    return TaskService(session)
