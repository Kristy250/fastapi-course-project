from typing import Annotated

from fastapi import APIRouter, Depends, status

from app.api.deps import CurrentUserDep, get_comment_service
from app.schemas.comment import CommentCreate, CommentRead
from app.services.comment_service import CommentService

router = APIRouter(tags=["comments"])

CommentServiceDep = Annotated[CommentService, Depends(get_comment_service)]


@router.post(
    "/tasks/{task_id}/comments",
    response_model=CommentRead,
    status_code=status.HTTP_201_CREATED,
)
async def create_comment(
    task_id: int, data: CommentCreate, user: CurrentUserDep, service: CommentServiceDep
) -> CommentRead:
    """Автор комментария — текущий пользователь из токена."""
    return await service.create_comment(task_id, data, user)


@router.get("/tasks/{task_id}/comments", response_model=list[CommentRead])
async def list_comments(task_id: int, service: CommentServiceDep) -> list[CommentRead]:
    return await service.list_comments(task_id)
