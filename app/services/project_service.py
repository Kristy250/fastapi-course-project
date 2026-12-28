"""Сервис проектов: бизнес-правила владения и изменения.

Работает только через ProjectRepository; SQL — в репозитории,
ошибки — доменные исключения.
"""

import logging

from app.core.exceptions import ConflictError, ForbiddenError, NotFoundError
from app.models.project import Project
from app.models.user import User
from app.repositories.projects import ProjectRepository
from app.schemas.project import ProjectCreate, ProjectDetail, ProjectRead, ProjectUpdate
from app.services.task_service import task_to_read

logger = logging.getLogger("app.services.projects")


def project_to_read(project: Project) -> ProjectRead:
    return ProjectRead(
        id=project.id,
        name=project.name,
        description=project.description,
        owner_id=project.owner_id,
        created_at=project.created_at,
    )


class ProjectService:
    def __init__(self, repository: ProjectRepository) -> None:
        self.repository = repository

    async def list_projects(self) -> list[ProjectRead]:
        return [project_to_read(p) for p in await self.repository.list_all()]

    async def get_project(self, project_id: int) -> ProjectDetail:
        project = await self.repository.get_with_tasks(project_id)
        if project is None:
            raise NotFoundError("Project not found")
        return ProjectDetail(
            id=project.id,
            name=project.name,
            description=project.description,
            owner_id=project.owner_id,
            created_at=project.created_at,
            tasks=[task_to_read(task) for task in project.tasks],
        )

    async def create_project(self, data: ProjectCreate, owner: User) -> ProjectRead:
        """Владелец проекта — пользователь из токена, а не из тела запроса."""
        project = Project(
            name=data.name,
            description=data.description,
            owner_id=owner.id,
        )
        project = await self.repository.add(project)
        logger.info(
            "Project created: id=%s name=%s owner=%s",
            project.id, project.name, owner.username,
        )
        return project_to_read(project)

    @staticmethod
    def _ensure_can_manage(project: Project, user: User) -> None:
        """Изменять и удалять проект может владелец или admin (иначе 403)."""
        if user.role != "admin" and project.owner_id != user.id:
            raise ForbiddenError("Only the project owner or an admin can do this")

    async def update_project(
        self, project_id: int, data: ProjectUpdate, user: User
    ) -> ProjectRead:
        project = await self.repository.get(project_id)
        if project is None:
            raise NotFoundError("Project not found")
        self._ensure_can_manage(project, user)
        for field, value in data.model_dump(exclude_unset=True).items():
            setattr(project, field, value)
        await self.repository.commit()
        await self.repository.refresh(project)
        return project_to_read(project)

    async def delete_project(self, project_id: int, user: User) -> None:
        project = await self.repository.get_with_tasks(project_id)
        if project is None:
            raise NotFoundError("Project not found")
        self._ensure_can_manage(project, user)
        if project.tasks:
            raise ConflictError("Project has tasks; delete or move them first")
        await self.repository.delete(project)
        logger.info("Project deleted: id=%s", project_id)
