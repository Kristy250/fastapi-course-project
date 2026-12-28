"""Сервис комментариев."""

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.comment import Comment
from app.models.task import Task
from app.models.user import User
from app.schemas.comment import CommentCreate, CommentRead
from app.schemas.user import UserRead


def _to_read(comment: Comment) -> CommentRead:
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
            created_at=user.created_at,
        ) if user is not None else None,
    )


class CommentService:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def _require_task(self, task_id: int) -> None:
        task = await self._session.get(Task, task_id)
        if task is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Task not found"
            )

    async def list_comments(self, task_id: int) -> list[CommentRead]:
        await self._require_task(task_id)
        # Жадная загрузка автора: один запрос на всех, а не по запросу
        # на каждый комментарий (N+1)
        stmt = (
            select(Comment)
            .where(Comment.task_id == task_id)
            .order_by(Comment.id)
            .options(selectinload(Comment.user))
        )
        rows = (await self._session.execute(stmt)).scalars().all()
        return [_to_read(comment) for comment in rows]

    async def create_comment(self, task_id: int, data: CommentCreate) -> CommentRead:
        await self._require_task(task_id)
        user = await self._session.get(User, data.user_id)
        if user is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="User not found"
            )
        comment = Comment(content=data.content, task_id=task_id, user_id=data.user_id)
        self._session.add(comment)
        await self._session.commit()
        await self._session.refresh(comment)
        return _to_read(comment)
