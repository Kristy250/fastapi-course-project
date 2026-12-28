"""Pydantic-схемы пользователя."""

from datetime import datetime

from pydantic import BaseModel, Field


class UserCreate(BaseModel):
    username: str = Field(min_length=3, max_length=50)
    email: str = Field(min_length=5, max_length=120)


class UserRead(BaseModel):
    id: int
    username: str
    email: str
    created_at: datetime | None = None
