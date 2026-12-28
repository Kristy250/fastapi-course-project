"""Pydantic-схемы задачи для входных и выходных данных API."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

from app.schemas.tag import TagRead

TaskStatus = Literal["todo", "in_progress", "done", "archived"]


class TaskCreate(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    description: str | None = None
    status: TaskStatus = "todo"


class TaskUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=200)
    description: str | None = None
    status: TaskStatus | None = None


class TaskRead(BaseModel):
    id: int
    title: str
    description: str | None
    status: TaskStatus
    created_at: datetime | None = None
    updated_at: datetime | None = None
    project_id: int | None = None
    tags: list[TagRead] = []
