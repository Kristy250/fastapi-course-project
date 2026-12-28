"""Pydantic-схемы комментария."""

from datetime import datetime

from pydantic import BaseModel, Field

from app.schemas.user import UserRead


class CommentCreate(BaseModel):
    content: str = Field(min_length=1, max_length=1000)
    # До ЛР №5 (аутентификации) пользователь передаётся в теле запроса;
    # после добавления JWT его заменит текущий пользователь из токена
    user_id: int


class CommentRead(BaseModel):
    id: int
    content: str
    task_id: int
    user_id: int
    created_at: datetime | None = None
    user: UserRead | None = None
