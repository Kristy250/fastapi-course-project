from typing import Annotated

from fastapi import APIRouter, Depends, status

from app.api.deps import get_project_service, get_task_service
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
async def create_project(data: ProjectCreate, service: ProjectServiceDep) -> ProjectRead:
    return await service.create_project(data)


@router.get("/{project_id}", response_model=ProjectDetail)
async def get_project(project_id: int, service: ProjectServiceDep) -> ProjectDetail:
    return await service.get_project(project_id)


@router.put("/{project_id}", response_model=ProjectRead)
async def update_project(
    project_id: int, data: ProjectUpdate, service: ProjectServiceDep
) -> ProjectRead:
    return await service.update_project(project_id, data)


@router.delete("/{project_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_project(project_id: int, service: ProjectServiceDep) -> None:
    await service.delete_project(project_id)


@router.post(
    "/{project_id}/tasks",
    response_model=TaskRead,
    status_code=status.HTTP_201_CREATED,
)
async def create_task_in_project(
    project_id: int, data: TaskCreate, service: TaskServiceDep
) -> TaskRead:
    return await service.create_in_project(project_id, data)
