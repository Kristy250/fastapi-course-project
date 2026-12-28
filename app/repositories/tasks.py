"""Репозиторий задач: выборки, пагинация, сортировка, фильтры, метки."""

from typing import Literal

from sqlalchemy import func, select
from sqlalchemy.orm import selectinload

from app.models.tag import Tag
from app.models.task import Task
from app.repositories.base import BaseRepository

# Допустимые поля сортировки: произвольное sort_by не приведёт к ошибке SQL
SortField = Literal["id", "title", "status", "created_at", "updated_at"]

_SORT_COLUMNS = {
    "id": Task.id,
    "title": Task.title,
    "status": Task.status,
    "created_at": Task.created_at,
    "updated_at": Task.updated_at,
}


class TaskRepository(BaseRepository[Task]):
    model = Task

    async def get_with_tags(self, task_id: int) -> Task | None:
        """Задача с заранее загруженными метками (без N+1)."""
        stmt = select(Task).where(Task.id == task_id).options(selectinload(Task.tags))
        return (await self._session.execute(stmt)).scalar_one_or_none()

    async def list_page(
        self,
        *,
        page: int,
        size: int,
        task_status: str | None,
        project_id: int | None,
        tag: str | None,
        sort_by: SortField,
        order: Literal["asc", "desc"],
    ) -> tuple[list[Task], int]:
        """Страница задач и общее количество по фильтру.

        Фильтры, сортировка и смещение собираются здесь; решение о числе
        страниц и формате Page — бизнес-логика, остаётся в сервисе.
        """
        stmt = select(Task)
        if task_status is not None:
            stmt = stmt.where(Task.status == task_status)
        if project_id is not None:
            stmt = stmt.where(Task.project_id == project_id)
        if tag:
            # Фильтр по метке: соединение с tags, distinct убирает дубли
            stmt = stmt.join(Task.tags).where(Tag.name == tag).distinct()

        # Общее количество считаем до сортировки и смещения страницы
        total = await self._session.scalar(
            select(func.count()).select_from(stmt.subquery())
        )
        total = total or 0

        column = _SORT_COLUMNS[sort_by]
        stmt = stmt.order_by(column.desc() if order == "desc" else column.asc())
        stmt = stmt.options(selectinload(Task.tags))
        stmt = stmt.offset((page - 1) * size).limit(size)

        rows = (await self._session.execute(stmt)).scalars().unique().all()
        return list(rows), total

    async def get_tag_by_name(self, name: str) -> Tag | None:
        stmt = select(Tag).where(Tag.name == name)
        return (await self._session.execute(stmt)).scalar_one_or_none()

    async def add_tag_to_task(self, task: Task, tag: Tag) -> None:
        if tag not in task.tags:
            task.tags.append(tag)
        await self._session.commit()
