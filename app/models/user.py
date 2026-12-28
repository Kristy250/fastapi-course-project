"""ORM-модель пользователя: таблица users."""

from datetime import datetime

from sqlalchemy import DateTime, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


class User(Base):
    """Пользователь системы: пароль в виде bcrypt-хэша и роль."""

    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    username: Mapped[str] = mapped_column(String(50), unique=True)
    email: Mapped[str] = mapped_column(String(120), unique=True)
    # Пароль хранится только как bcrypt-хэш. nullable — колонку добавляет
    # миграция ЛР №5, а у старых пользователей пароля нет
    password_hash: Mapped[str | None] = mapped_column(String(255), nullable=True)
    # Роли: admin, manager, user. Первый зарегистрированный получает admin,
    # иначе роль admin в системе не появилось бы ни у кого
    role: Mapped[str] = mapped_column(String(20), default="user", server_default="user")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)

    projects: Mapped[list["Project"]] = relationship(back_populates="owner")
    comments: Mapped[list["Comment"]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )
    attachments: Mapped[list["Attachment"]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:
        return f"User(id={self.id!r}, username={self.username!r}, role={self.role!r})"
