"""Сервис задач: бизнес-логика CRUD поверх сессии базы данных."""

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.task import Task
from app.schemas.task import TaskCreate, TaskRead, TaskUpdate


def _to_read(task: Task) -> TaskRead:
    """Преобразует ORM-модель в Pydantic-схему ответа."""
    return TaskRead(
        id=task.id,
        title=task.title,
        description=task.description,
        status=task.status,
        created_at=task.created_at,
        updated_at=task.updated_at,
    )


class TaskService:
    """Операции с задачами. Работает через сессию БД, полученную зависимостью."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def list_tasks(self) -> list[TaskRead]:
        result = await self._session.execute(select(Task).order_by(Task.id))
        return [_to_read(task) for task in result.scalars().all()]

    async def get_task(self, task_id: int) -> TaskRead | None:
        task = await self._session.get(Task, task_id)
        return _to_read(task) if task is not None else None

    async def create_task(self, data: TaskCreate) -> TaskRead:
        task = Task(title=data.title, description=data.description, status=data.status)
        self._session.add(task)
        await self._session.commit()
        await self._session.refresh(task)
        return _to_read(task)

    async def update_task(self, task_id: int, data: TaskUpdate) -> TaskRead | None:
        task = await self._session.get(Task, task_id)
        if task is None:
            return None
        for field, value in data.model_dump(exclude_unset=True).items():
            setattr(task, field, value)
        await self._session.commit()
        await self._session.refresh(task)
        return _to_read(task)

    async def delete_task(self, task_id: int) -> bool:
        task = await self._session.get(Task, task_id)
        if task is None:
            return False
        await self._session.delete(task)
        await self._session.commit()
        return True
