from typing import Annotated

from fastapi import APIRouter, Depends, status

from app.api.deps import CurrentUserDep, get_project_service, get_task_service
from app.schemas.project import ProjectCreate, ProjectDetail, ProjectRead, ProjectUpdate
from app.schemas.task import TaskCreate, TaskRead
from app.services.project_service import ProjectService
from app.services.task_service import TaskService

router = APIRouter(prefix="/projects", tags=["projects"])

ProjectServiceDep = Annotated[ProjectService, Depends(get_project_service)]
TaskServiceDep = Annotated[TaskService, Depends(get_task_service)]


@router.get("", response_model=list[ProjectRead])
async def list_projects(service: ProjectServiceDep) -> list[ProjectRead]:
    return await service.list_projects()


@router.post("", response_model=ProjectRead, status_code=status.HTTP_201_CREATED)
async def create_project(
    data: ProjectCreate, user: CurrentUserDep, service: ProjectServiceDep
) -> ProjectRead:
    """Создание проекта: владелец — текущий пользователь из токена."""
    return await service.create_project(data, user)


@router.get("/{project_id}", response_model=ProjectDetail)
async def get_project(project_id: int, service: ProjectServiceDep) -> ProjectDetail:
    return await service.get_project(project_id)


@router.put("/{project_id}", response_model=ProjectRead)
async def update_project(
    project_id: int,
    data: ProjectUpdate,
    user: CurrentUserDep,
    service: ProjectServiceDep,
) -> ProjectRead:
    """Изменение проекта: владелец или админ (иначе 403)."""
    return await service.update_project(project_id, data, user)


@router.delete("/{project_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_project(
    project_id: int, user: CurrentUserDep, service: ProjectServiceDep
) -> None:
    """Удаление проекта: владелец или админ; с задачами — 409."""
    await service.delete_project(project_id, user)


@router.post(
    "/{project_id}/tasks",
    response_model=TaskRead,
    status_code=status.HTTP_201_CREATED,
)
async def create_task_in_project(
    project_id: int, data: TaskCreate, service: TaskServiceDep
) -> TaskRead:
    return await service.create_in_project(project_id, data)
