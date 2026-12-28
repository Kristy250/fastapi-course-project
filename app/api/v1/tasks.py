from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Query, status

from app.api.deps import CurrentUserDep, get_task_service
from app.schemas.page import Page
from app.schemas.task import TaskCreate, TaskRead, TaskStatus, TaskUpdate
from app.services.task_service import SortField, TaskService

router = APIRouter(prefix="/tasks", tags=["tasks"])

TaskServiceDep = Annotated[TaskService, Depends(get_task_service)]


@router.get("", response_model=Page[TaskRead])
async def list_tasks(
    service: TaskServiceDep,
    page: int = Query(default=1, ge=1),
    size: int = Query(default=10, ge=1, le=100),
    status: TaskStatus | None = Query(default=None),
    project_id: int | None = Query(default=None),
    tag: str | None = Query(default=None, min_length=1, max_length=50),
    sort_by: SortField = Query(default="created_at"),
    order: Literal["asc", "desc"] = Query(default="desc"),
) -> Page[TaskRead]:
    return await service.list_tasks(
        page=page,
        size=size,
        task_status=status,
        project_id=project_id,
        tag=tag,
        sort_by=sort_by,
        order=order,
    )


@router.get("/{task_id}", response_model=TaskRead)
async def get_task(task_id: int, service: TaskServiceDep) -> TaskRead:
    return await service.get_task(task_id)


@router.post("", response_model=TaskRead, status_code=status.HTTP_201_CREATED)
async def create_task(data: TaskCreate, service: TaskServiceDep) -> TaskRead:
    return await service.create_task(data)


@router.put("/{task_id}", response_model=TaskRead)
async def update_task(
    task_id: int, data: TaskUpdate, user: CurrentUserDep, service: TaskServiceDep
) -> TaskRead:
    """Изменение задачи: владелец проекта или админ (для задач в проекте)."""
    return await service.update_task(task_id, data, user)


@router.delete("/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_task(
    task_id: int, user: CurrentUserDep, service: TaskServiceDep
) -> None:
    """Удаление задачи: владелец проекта или админ (для задач в проекте)."""
    await service.delete_task(task_id, user)
