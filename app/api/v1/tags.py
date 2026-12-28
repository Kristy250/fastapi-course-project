from fastapi import APIRouter

from app.api.deps import TaskServiceDep
from app.schemas.tag import TagCreate
from app.schemas.task import TaskRead

router = APIRouter(tags=["tags"])


@router.post("/tasks/{task_id}/tags", response_model=TaskRead)
async def add_tag(task_id: int, data: TagCreate, service: TaskServiceDep) -> TaskRead:
    """Привязывает метку к задаче (создаёт метку, если её ещё нет)."""
    return await service.add_tag(task_id, data.name)
