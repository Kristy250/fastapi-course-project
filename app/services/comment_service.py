"""Сервис комментариев: проверка задачи и автор из токена."""

import logging

from app.core.exceptions import NotFoundError
from app.models.comment import Comment
from app.models.user import User
from app.repositories.comments import CommentRepository
from app.repositories.tasks import TaskRepository
from app.schemas.comment import CommentCreate, CommentRead
from app.schemas.user import UserRead

logger = logging.getLogger("app.services.comments")


def _to_read(comment: Comment, user: User | None = None) -> CommentRead:
    """Схема комментария.

    Автор передаётся явно при создании (у нового комментария связь
    ещё не загружена) или берётся из жадно загруженной связи при списке.
    """
    if user is None:
        user = comment.user
    return CommentRead(
        id=comment.id,
        content=comment.content,
        task_id=comment.task_id,
        user_id=comment.user_id,
        created_at=comment.created_at,
        user=UserRead(
            id=user.id,
            username=user.username,
            email=user.email,
            role=user.role,
            created_at=user.created_at,
        ) if user is not None else None,
    )


class CommentService:
    def __init__(
        self, comments: CommentRepository, tasks: TaskRepository
    ) -> None:
        self._comments = comments
        self._tasks = tasks

    async def _require_task(self, task_id: int) -> None:
        if await self._tasks.get(task_id) is None:
            raise NotFoundError("Task not found")

    async def list_comments(self, task_id: int) -> list[CommentRead]:
        await self._require_task(task_id)
        rows = await self._comments.list_for_task(task_id)
        return [_to_read(comment) for comment in rows]

    async def create_comment(
        self, task_id: int, data: CommentCreate, user: User
    ) -> CommentRead:
        """Создание комментария: автор — текущий пользователь из токена."""
        await self._require_task(task_id)
        comment = Comment(content=data.content, task_id=task_id, user_id=user.id)
        comment = await self._comments.add(comment)
        logger.info(
            "Comment created: id=%s task_id=%s user=%s",
            comment.id, task_id, user.username,
        )
        return _to_read(comment, user=user)
