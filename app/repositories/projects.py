"""Репозиторий проектов: запросы к таблице projects."""

from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.models.project import Project
from app.models.task import Task
from app.repositories.base import BaseRepository


class ProjectRepository(BaseRepository[Project]):
    model = Project

    async def list_all(self) -> list[Project]:
        result = await self._session.execute(select(Project).order_by(Project.id))
        return list(result.scalars().all())

    async def get_with_tasks(self, project_id: int) -> Project | None:
        """Проект с задачами и метками задач: два запроса вместо N+1."""
        stmt = (
            select(Project)
            .where(Project.id == project_id)
            .options(selectinload(Project.tasks).selectinload(Task.tags))
        )
        return (await self._session.execute(stmt)).scalar_one_or_none()
