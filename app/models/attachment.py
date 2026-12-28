"""ORM-модель вложения: таблица attachments."""

from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

if TYPE_CHECKING:
    from app.models.task import Task
    from app.models.user import User


class Attachment(Base):
    """Вложение к задаче. В базе только метаданные, сам файл лежит в uploads/."""

    __tablename__ = "attachments"

    id: Mapped[int] = mapped_column(primary_key=True)
    # Оригинальное имя файла, которое увидит пользователь при скачивании
    original_filename: Mapped[str] = mapped_column(String(255))
    # Путь на диске: uploads/<uuid4><расширение> — оригинальное имя не
    # попадает в файловую систему, это защита от path traversal
    file_path: Mapped[str] = mapped_column(String(500))
    content_type: Mapped[str] = mapped_column(String(100))
    # Размер файла в байтах
    size: Mapped[int] = mapped_column()
    task_id: Mapped[int] = mapped_column(ForeignKey("tasks.id"))
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)

    task: Mapped["Task"] = relationship(back_populates="attachments")
    user: Mapped["User"] = relationship(back_populates="attachments")

    def __repr__(self) -> str:
        return f"Attachment(id={self.id!r}, file={self.original_filename!r})"
