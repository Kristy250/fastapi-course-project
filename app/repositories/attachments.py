"""Репозиторий вложений: запросы к таблице attachments."""

from sqlalchemy import select

from app.models.attachment import Attachment
from app.repositories.base import BaseRepository


class AttachmentRepository(BaseRepository[Attachment]):
    model = Attachment

    async def list_for_task(self, task_id: int) -> list[Attachment]:
        stmt = select(Attachment).where(Attachment.task_id == task_id).order_by(Attachment.id)
        return list((await self._session.execute(stmt)).scalars().all())
