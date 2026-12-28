"""Pydantic-схемы комментария."""

from datetime import datetime

from pydantic import BaseModel, Field

from app.schemas.user import UserRead


class CommentCreate(BaseModel):
    # С ЛР №5 автор комментария — текущий пользователь из токена,
    # в теле запроса больше не передаётся
    content: str = Field(min_length=1, max_length=1000)


class CommentRead(BaseModel):
    id: int
    content: str
    task_id: int
    user_id: int
    created_at: datetime | None = None
    user: UserRead | None = None
