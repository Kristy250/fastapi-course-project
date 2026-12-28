from typing import Annotated

from fastapi import APIRouter, Depends

from app.api.deps import get_task_service
from app.schemas.tag import TagCreate
from app.schemas.task import TaskRead
from app.services.task_service import TaskService

router = APIRouter(tags=["tags"])

TaskServiceDep = Annotated[TaskService, Depends(get_task_service)]


@router.post("/tasks/{task_id}/tags", response_model=TaskRead)
async def add_tag(task_id: int, data: TagCreate, service: TaskServiceDep) -> TaskRead:
    """Привязывает метку к задаче (создаёт метку, если её ещё нет)."""
    return await service.add_tag(task_id, data.name)
