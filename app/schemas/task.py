from pydantic import BaseModel, Field


class TaskCreate(BaseModel):
    """Данные для создания задачи."""

    title: str = Field(min_length=1, max_length=200)
    description: str | None = None


class TaskUpdate(BaseModel):
    """Данные для частичного обновления задачи."""

    title: str | None = Field(default=None, min_length=1, max_length=200)
    description: str | None = None


class TaskRead(BaseModel):
    """Задача, возвращаемая клиенту."""

    id: int
    title: str
    description: str | None
