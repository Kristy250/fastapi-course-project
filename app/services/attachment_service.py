"""Сервис вложений: проверки файлов, права, фоновая задача.

Файлы сохраняются на диск (не SQL) — это тоже зона сервиса;
метаданные в БД идут через AttachmentRepository.
"""

import logging
import os
import uuid
from pathlib import Path

from fastapi import BackgroundTasks, UploadFile

from app.core.background import log_upload_event
from app.core.config import settings
from app.core.exceptions import (
    ForbiddenError,
    NotFoundError,
    PayloadTooLargeError,
    ValidationError,
)
from app.models.attachment import Attachment
from app.models.project import Project
from app.models.task import Task
from app.models.user import User
from app.repositories.attachments import AttachmentRepository
from app.repositories.projects import ProjectRepository
from app.repositories.tasks import TaskRepository
from app.schemas.attachment import AttachmentRead

logger = logging.getLogger("app.services.attachments")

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
    def __init__(
        self,
        attachments: AttachmentRepository,
        tasks: TaskRepository,
        projects: ProjectRepository,
    ) -> None:
        self._attachments = attachments
        self._tasks = tasks
        self._projects = projects

    async def _require_task(self, task_id: int) -> Task:
        task = await self._tasks.get(task_id)
        if task is None:
            raise NotFoundError("Task not found")
        return task

    @staticmethod
    def _ensure_can_access(task: Task, project: Project | None, user: User) -> None:
        """Загружать вложения может тот, кто вправе менять задачу:
        для задачи в проекте — владелец проекта или admin,
        для свободной задачи — любой аутентифицированный."""
        if task.project_id is None:
            return
        if user.role != "admin" and (project is None or project.owner_id != user.id):
            raise ForbiddenError("Only the project owner or an admin can do this")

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
            await self._projects.get(task.project_id)
            if task.project_id is not None
            else None
        )
        self._ensure_can_access(task, project, user)

        original = upload.filename or ""
        if not original:
            raise ValidationError("Filename is required")
        suffix = Path(original).suffix.lower()
        if suffix in FORBIDDEN_EXTENSIONS:
            raise ValidationError(f"Forbidden file type: {suffix}")

        # Читаем на один байт больше лимита: перерасход памяти невозможен
        content = await upload.read(settings.max_file_size + 1)
        if not content:
            raise ValidationError("Empty file")
        if len(content) > settings.max_file_size:
            raise PayloadTooLargeError(
                f"File too large (max {settings.max_file_size_mb} MiB)"
            )

        os.makedirs(settings.upload_dir, exist_ok=True)
        stored_name = uuid.uuid4().hex + suffix
        file_path = os.path.join(settings.upload_dir, stored_name).replace("\\", "/")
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
        attachment = await self._attachments.add(attachment)
        logger.info(
            "Attachment uploaded: id=%s task_id=%s user=%s size=%s",
            attachment.id, task_id, user.username, len(content),
        )

        # Фоновая задача: ответ клиенту уходит сразу, лог допишется после
        background_tasks.add_task(
            log_upload_event, user.username, original, len(content)
        )
        return attachment_to_read(attachment)

    async def list_for_task(self, task_id: int) -> list[AttachmentRead]:
        """Метаданные всех вложений задачи."""
        await self._require_task(task_id)
        rows = await self._attachments.list_for_task(task_id)
        return [attachment_to_read(a) for a in rows]

    async def get_attachment(self, attachment_id: int) -> Attachment:
        """Возвращает запись вложения (для маршрута скачивания)."""
        attachment = await self._attachments.get(attachment_id)
        if attachment is None:
            raise NotFoundError("Attachment not found")
        if not os.path.isfile(attachment.file_path):
            raise NotFoundError("File missing on disk")
        return attachment

    async def delete_attachment(self, attachment_id: int, user: User) -> None:
        """Удаляет метаданные и физический файл.

        Права: тот, кто загрузил файл, владелец проекта задачи или admin.
        """
        attachment = await self._attachments.get(attachment_id)
        if attachment is None:
            raise NotFoundError("Attachment not found")
        allowed = user.role == "admin" or attachment.user_id == user.id
        if not allowed:
            task = await self._tasks.get(attachment.task_id)
            if task is not None and task.project_id is not None:
                project = await self._projects.get(task.project_id)
                allowed = project is not None and project.owner_id == user.id
        if not allowed:
            raise ForbiddenError(
                "Only the uploader, the project owner or an admin can do this"
            )
        await self._attachments.delete(attachment)
        try:
            os.remove(attachment.file_path)
        except OSError:
            # Файла на диске уже нет — метаданные всё равно удалены
            pass
        logger.info("Attachment deleted: id=%s", attachment_id)
