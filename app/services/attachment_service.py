"""Сервис вложений: загрузка файлов на диск, метаданные в БД, права."""

import os
import uuid
from pathlib import Path

from fastapi import BackgroundTasks, HTTPException, UploadFile, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.background import log_upload_event
from app.core.config import LOG_DIR, MAX_FILE_SIZE, UPLOAD_DIR
from app.models.attachment import Attachment
from app.models.project import Project
from app.models.task import Task
from app.models.user import User
from app.schemas.attachment import AttachmentRead

# Опасные расширения: исполняемые файлы и скрипты. Такой файл запрещено
# загружать независимо от содержимого — 422
FORBIDDEN_EXTENSIONS = {".exe", ".bat", ".cmd", ".sh", ".com", ".scr", ".msi", ".ps1"}


def attachment_to_read(attachment: Attachment) -> AttachmentRead:
    return AttachmentRead(
        id=attachment.id,
        original_filename=attachment.original_filename,
        file_path=attachment.file_path,
        content_type=attachment.content_type,
        size=attachment.size,
        task_id=attachment.task_id,
        user_id=attachment.user_id,
        created_at=attachment.created_at,
    )


class AttachmentService:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def _require_task(self, task_id: int) -> Task:
        task = await self._session.get(Task, task_id)
        if task is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Task not found"
            )
        return task

    @staticmethod
    def _ensure_can_access(task: Task, project: Project | None, user: User) -> None:
        """Загружать вложения может тот, кто вправе менять задачу:
        для задачи в проекте — владелец проекта или admin,
        для свободной задачи — любой аутентифицированный."""
        if task.project_id is None:
            return
        if user.role != "admin" and project.owner_id != user.id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Only the project owner or an admin can do this",
            )

    async def create_attachment(
        self,
        task_id: int,
        upload: UploadFile,
        user: User,
        background_tasks: BackgroundTasks,
    ) -> AttachmentRead:
        """Проверки, сохранение файла на диск, метаданные в БД, фон-задача."""
        task = await self._require_task(task_id)
        project = (
            await self._session.get(Project, task.project_id)
            if task.project_id is not None
            else None
        )
        self._ensure_can_access(task, project, user)

        original = upload.filename or ""
        if not original:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="Filename is required",
            )
        suffix = Path(original).suffix.lower()
        if suffix in FORBIDDEN_EXTENSIONS:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=f"Forbidden file type: {suffix}",
            )

        # Читаем на один байт больше лимита: перерасход памяти невозможен
        content = await upload.read(MAX_FILE_SIZE + 1)
        if not content:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="Empty file",
            )
        if len(content) > MAX_FILE_SIZE:
            raise HTTPException(
                status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                detail=f"File too large (max {MAX_FILE_SIZE // (1024 * 1024)} MiB)",
            )

        os.makedirs(UPLOAD_DIR, exist_ok=True)
        stored_name = uuid.uuid4().hex + suffix
        file_path = os.path.join(UPLOAD_DIR, stored_name).replace("\\", "/")
        with open(file_path, "wb") as fh:
            fh.write(content)

        attachment = Attachment(
            original_filename=original,
            file_path=file_path,
            content_type=upload.content_type or "application/octet-stream",
            size=len(content),
            task_id=task_id,
            user_id=user.id,
        )
        self._session.add(attachment)
        await self._session.commit()
        await self._session.refresh(attachment)

        # Фоновая задача: ответ клиенту уходит сразу, лог допишется после
        background_tasks.add_task(log_upload_event, user.username, original, len(content))
        return attachment_to_read(attachment)

    async def list_for_task(self, task_id: int) -> list[AttachmentRead]:
        """Метаданные всех вложений задачи."""
        await self._require_task(task_id)
        stmt = select(Attachment).where(Attachment.task_id == task_id).order_by(Attachment.id)
        rows = (await self._session.execute(stmt)).scalars().all()
        return [attachment_to_read(attachment) for attachment in rows]

    async def get_attachment(self, attachment_id: int) -> Attachment:
        """Возвращает запись вложения (для маршрута скачивания)."""
        attachment = await self._session.get(Attachment, attachment_id)
        if attachment is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Attachment not found"
            )
        if not os.path.isfile(attachment.file_path):
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="File missing on disk"
            )
        return attachment

    async def delete_attachment(self, attachment_id: int, user: User) -> None:
        """Удаляет метаданные и физический файл.

        Права: тот, кто загрузил файл, владелец проекта задачи или admin.
        """
        attachment = await self._session.get(Attachment, attachment_id)
        if attachment is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Attachment not found"
            )
        allowed = user.role == "admin" or attachment.user_id == user.id
        if not allowed:
            task = await self._session.get(Task, attachment.task_id)
            if task is not None and task.project_id is not None:
                project = await self._session.get(Project, task.project_id)
                allowed = project is not None and project.owner_id == user.id
        if not allowed:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Only the uploader, the project owner or an admin can do this",
            )
        await self._session.delete(attachment)
        await self._session.commit()
        try:
            os.remove(attachment.file_path)
        except OSError:
            # Файла на диске уже нет — метаданные всё равно удалены
            pass
