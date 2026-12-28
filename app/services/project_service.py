"""Сервис проектов."""

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.project import Project
from app.models.task import Task
from app.models.user import User
from app.schemas.project import ProjectCreate, ProjectDetail, ProjectRead, ProjectUpdate
from app.services.task_service import task_to_read


def _to_read(project: Project) -> ProjectRead:
    return ProjectRead(
        id=project.id,
        name=project.name,
        description=project.description,
        owner_id=project.owner_id,
        created_at=project.created_at,
    )


class ProjectService:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def list_projects(self) -> list[ProjectRead]:
        result = await self._session.execute(select(Project).order_by(Project.id))
        return [_to_read(project) for project in result.scalars().all()]

    async def get_project(self, project_id: int) -> ProjectDetail:
        # Жадная загрузка в два уровня: задачи проекта и метки каждой задачи.
        # Два запроса вместо N+1 (по запросу на каждую задачу)
        stmt = (
            select(Project)
            .where(Project.id == project_id)
            .options(selectinload(Project.tasks).selectinload(Task.tags))
        )
        project = (await self._session.execute(stmt)).scalar_one_or_none()
        if project is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Project not found"
            )
        return ProjectDetail(
            id=project.id,
            name=project.name,
            description=project.description,
            owner_id=project.owner_id,
            created_at=project.created_at,
            tasks=[task_to_read(task) for task in project.tasks],
        )

    async def create_project(self, data: ProjectCreate) -> ProjectRead:
        owner = await self._session.get(User, data.owner_id)
        if owner is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="User not found"
            )
        project = Project(
            name=data.name,
            description=data.description,
            owner_id=data.owner_id,
        )
        self._session.add(project)
        await self._session.commit()
        await self._session.refresh(project)
        return _to_read(project)

    async def update_project(self, project_id: int, data: ProjectUpdate) -> ProjectRead:
        project = await self._session.get(Project, project_id)
        if project is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Project not found"
            )
        for field, value in data.model_dump(exclude_unset=True).items():
            setattr(project, field, value)
        await self._session.commit()
        await self._session.refresh(project)
        return _to_read(project)

    async def delete_project(self, project_id: int) -> None:
        stmt = (
            select(Project)
            .where(Project.id == project_id)
            .options(selectinload(Project.tasks))
        )
        project = (await self._session.execute(stmt)).scalar_one_or_none()
        if project is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Project not found"
            )
        if project.tasks:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Project has tasks; delete or move them first",
            )
        await self._session.delete(project)
        await self._session.commit()
