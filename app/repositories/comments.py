"""Репозиторий комментариев: запросы к таблице comments."""

from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.models.comment import Comment
from app.repositories.base import BaseRepository


class CommentRepository(BaseRepository[Comment]):
    model = Comment

    async def list_for_task(self, task_id: int) -> list[Comment]:
        """Комментарии задачи с заранее загруженными авторами."""
        stmt = (
            select(Comment)
            .where(Comment.task_id == task_id)
            .order_by(Comment.id)
            .options(selectinload(Comment.user))
        )
        result = await self._session.execute(stmt)
        return list(result.scalars().all())
