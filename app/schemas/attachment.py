"""Pydantic-схемы вложения."""

from datetime import datetime

from pydantic import BaseModel


class AttachmentRead(BaseModel):
    """Метаданные вложения. Сам файл отдаёт отдельный маршрут скачивания."""

    id: int
    original_filename: str
    file_path: str
    content_type: str
    size: int
    task_id: int
    user_id: int
    created_at: datetime | None = None
