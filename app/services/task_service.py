"""Сервис задач: CRUD, пагинация, сортировка, фильтрация, метки, права."""

import math
from typing import Literal

from fastapi import HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.project import Project
from app.models.tag import Tag
from app.models.task import Task
from app.models.user import User
from app.schemas.page import Page
from app.schemas.tag import TagRead
from app.schemas.task import TaskCreate, TaskRead, TaskUpdate

# Допустимые поля сортировки: произвольное sort_by не приведёт к ошибке SQL
SortField = Literal["id", "title", "status", "created_at", "updated_at"]

_SORT_COLUMNS = {
    "id": Task.id,
    "title": Task.title,
    "status": Task.status,
    "created_at": Task.created_at,
    "updated_at": Task.updated_at,
}


def task_to_read(task: Task, *, tags: list[TagRead] | None = None) -> TaskRead:
    """Преобразует ORM-модель в схему ответа.

    Метки берутся из загруженной связи. Если список тегов не передан явно,
    связь должна быть загружена заранее (selectinload): в async-режиме
    SQLAlchemy не умеет догружать связи лениво.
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
    """Операции с задачами. Работает через сессию БД текущего запроса."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def _get_loaded_task(self, task_id: int) -> Task:
        """Возвращает задачу с заранее загруженными метками (без N+1)."""
        stmt = select(Task).where(Task.id == task_id).options(selectinload(Task.tags))
        task = (await self._session.execute(stmt)).scalar_one_or_none()
        if task is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Task not found"
            )
        return task

    async def _ensure_can_modify(self, task: Task, user: User) -> None:
        """Права на изменение задачи (методичка ЛР №5).

        Задача внутри проекта — только владелец проекта или admin.
        Свободная задача вне проекта — любой аутентифицированный пользователь.
        """
        if task.project_id is None:
            return
        project = await self._session.get(Project, task.project_id)
        if project is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Project not found"
            )
        if user.role != "admin" and project.owner_id != user.id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Only the project owner or an admin can do this",
            )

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
        pages = (total + size - 1) // size if total else 0
        return Page(
            items=[task_to_read(task) for task in rows],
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
        self._session.add(task)
        await self._session.commit()
        await self._session.refresh(task)
        # У новой задачи меток ещё нет; связь не трогаем, чтобы не вызвать
        # ленивую загрузку в async-режиме
        return task_to_read(task, tags=[])

    async def create_in_project(self, project_id: int, data: TaskCreate) -> TaskRead:
        project = await self._session.get(Project, project_id)
        if project is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Project not found"
            )
        task = Task(
            title=data.title,
            description=data.description,
            status=data.status,
            project_id=project_id,
        )
        self._session.add(task)
        await self._session.commit()
        await self._session.refresh(task)
        return task_to_read(task, tags=[])

    async def update_task(self, task_id: int, data: TaskUpdate, user: User) -> TaskRead:
        task = await self._get_loaded_task(task_id)
        await self._ensure_can_modify(task, user)
        for field, value in data.model_dump(exclude_unset=True).items():
            setattr(task, field, value)
        await self._session.commit()
        await self._session.refresh(task)
        return task_to_read(task)

    async def delete_task(self, task_id: int, user: User) -> None:
        task = await self._get_loaded_task(task_id)
        await self._ensure_can_modify(task, user)
        # Комментарии задачи удалятся каскадом (cascade="all, delete-orphan")
        await self._session.delete(task)
        await self._session.commit()

    async def add_tag(self, task_id: int, tag_name: str) -> TaskRead:
        """Привязывает метку к задаче; создаёт метку, если её ещё нет."""
        task = await self._get_loaded_task(task_id)
        stmt = select(Tag).where(Tag.name == tag_name)
        tag = (await self._session.execute(stmt)).scalar_one_or_none()
        if tag is None:
            tag = Tag(name=tag_name)
            self._session.add(tag)
        if tag not in task.tags:
            task.tags.append(tag)
        await self._session.commit()
        await self._session.refresh(task)
        return task_to_read(task)
