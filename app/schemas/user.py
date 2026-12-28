"""Pydantic-схемы пользователя."""

from datetime import datetime

from pydantic import BaseModel, Field


class UserRegister(BaseModel):
    """Данные регистрации (POST /auth/register)."""

    username: str = Field(min_length=3, max_length=50)
    email: str = Field(min_length=5, max_length=120)
    password: str = Field(min_length=6, max_length=128)


class UserUpdateMe(BaseModel):
    """Изменение своего профиля (PUT /users/me): поля необязательные."""

    username: str | None = Field(default=None, min_length=3, max_length=50)
    email: str | None = Field(default=None, min_length=5, max_length=120)


class UserRead(BaseModel):
    id: int
    username: str
    email: str
    role: str
    created_at: datetime | None = None
