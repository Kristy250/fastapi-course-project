"""Сервис задач: права, пагинация, метки.

SQL-выборки делегированы TaskRepository и ProjectRepository;
сервис содержит только бизнес-правила и сборку страницы.
"""

import logging
from typing import Literal

from app.core.exceptions import ForbiddenError, NotFoundError
from app.models.project import Project
from app.models.tag import Tag
from app.models.task import Task
from app.models.user import User
from app.repositories.projects import ProjectRepository
from app.repositories.tasks import SortField, TaskRepository
from app.schemas.page import Page
from app.schemas.tag import TagRead
from app.schemas.task import TaskCreate, TaskRead, TaskUpdate

logger = logging.getLogger("app.services.tasks")


def task_to_read(task: Task, *, tags: list[TagRead] | None = None) -> TaskRead:
    """Преобразует ORM-модель в схему ответа.

    Метки берутся из загруженной связи: в async-режиме SQLAlchemy
    не умеет догружать связи лениво.
    """
    if tags is None:
        tags = [TagRead(id=t.id, name=t.name) for t in task.tags]
    return TaskRead(
        id=task.id,
        title=task.title,
        description=task.description,
        status=task.status,
        created_at=task.created_at,
        updated_at=task.updated_at,
        project_id=task.project_id,
        tags=tags,
    )


class TaskService:
    def __init__(
        self, repository: TaskRepository, projects: ProjectRepository
    ) -> None:
        self.repository = repository
        self._projects = projects

    async def _get_loaded_task(self, task_id: int) -> Task:
        task = await self.repository.get_with_tags(task_id)
        if task is None:
            raise NotFoundError("Task not found")
        return task

    def _ensure_can_modify(
        self, task: Task, project: Project | None, user: User
    ) -> None:
        """Задача в проекте — владелец проекта или admin; свободная — любой."""
        if task.project_id is None:
            return
        if user.role != "admin" and (
            project is None or project.owner_id != user.id
        ):
            raise ForbiddenError("Only the project owner or an admin can do this")

    async def list_tasks(
        self,
        *,
        page: int,
        size: int,
        task_status: str | None,
        project_id: int | None,
        tag: str | None,
        sort_by: SortField,
        order: Literal["asc", "desc"],
    ) -> Page[TaskRead]:
        """Список задач: пагинация + сортировка + фильтрация."""
        items, total = await self.repository.list_page(
            page=page,
            size=size,
            task_status=task_status,
            project_id=project_id,
            tag=tag,
            sort_by=sort_by,
            order=order,
        )
        pages = (total + size - 1) // size if total else 0
        return Page(
            items=[task_to_read(task) for task in items],
            total=total,
            page=page,
            size=size,
            pages=pages,
        )

    async def get_task(self, task_id: int) -> TaskRead:
        task = await self._get_loaded_task(task_id)
        return task_to_read(task)

    async def create_task(self, data: TaskCreate) -> TaskRead:
        """Задача без проекта (project_id можно добавить позже)."""
        task = Task(title=data.title, description=data.description, status=data.status)
        task = await self.repository.add(task)
        logger.info("Task created: id=%s title=%s", task.id, task.title)
        # У новой задачи меток ещё нет; связь не трогаем, чтобы не вызвать
        # ленивую загрузку в async-режиме
        return task_to_read(task, tags=[])

    async def create_in_project(self, project_id: int, data: TaskCreate) -> TaskRead:
        project = await self._projects.get(project_id)
        if project is None:
            raise NotFoundError("Project not found")
        task = Task(
            title=data.title,
            description=data.description,
            status=data.status,
            project_id=project_id,
        )
        task = await self.repository.add(task)
        logger.info(
            "Task created in project: id=%s project_id=%s", task.id, project_id
        )
        return task_to_read(task, tags=[])

    async def update_task(
        self, task_id: int, data: TaskUpdate, user: User
    ) -> TaskRead:
        task = await self._get_loaded_task(task_id)
        project = (
            await self._projects.get(task.project_id)
            if task.project_id is not None
            else None
        )
        self._ensure_can_modify(task, project, user)
        for field, value in data.model_dump(exclude_unset=True).items():
            setattr(task, field, value)
        await self.repository.commit()
        return task_to_read(task)

    async def delete_task(self, task_id: int, user: User) -> None:
        task = await self._get_loaded_task(task_id)
        project = (
            await self._projects.get(task.project_id)
            if task.project_id is not None
            else None
        )
        self._ensure_can_modify(task, project, user)
        # Комментарии и вложения задачи удалятся каскадом
        # (cascade="all, delete-orphan")
        await self.repository.delete(task)
        logger.info("Task deleted: id=%s", task_id)

    async def add_tag(self, task_id: int, tag_name: str) -> TaskRead:
        """Привязывает метку к задаче; создаёт метку, если её ещё нет."""
        task = await self._get_loaded_task(task_id)
        tag = await self.repository.get_tag_by_name(tag_name)
        if tag is None:
            tag = await self.repository.add(Tag(name=tag_name))
        await self.repository.add_tag_to_task(task, tag)
        return task_to_read(task)
