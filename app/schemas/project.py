"""Pydantic-схемы проекта."""

from datetime import datetime

from pydantic import BaseModel, Field

from app.schemas.task import TaskRead


class ProjectCreate(BaseModel):
    # С ЛР №5 владельцем проекта становится текущий пользователь из токена,
    # owner_id из тела запроса больше не принимается
    name: str = Field(min_length=1, max_length=100)
    description: str | None = None


class ProjectUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=100)
    description: str | None = None


class ProjectRead(BaseModel):
    id: int
    name: str
    description: str | None
    owner_id: int
    created_at: datetime | None = None


class ProjectDetail(ProjectRead):
    """Проект вместе со списком его задач (жадная загрузка)."""

    tasks: list[TaskRead] = []
