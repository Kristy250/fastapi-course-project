"""Маршруты вложений: загрузка, список, скачивание, удаление."""

from typing import Annotated

from fastapi import APIRouter, BackgroundTasks, Depends, UploadFile, status
from fastapi.responses import FileResponse

from app.api.deps import CurrentUserDep, get_attachment_service
from app.schemas.attachment import AttachmentRead
from app.services.attachment_service import AttachmentService

router = APIRouter(tags=["attachments"])

AttachmentServiceDep = Annotated[AttachmentService, Depends(get_attachment_service)]


@router.post(
    "/tasks/{task_id}/attachments",
    response_model=AttachmentRead,
    status_code=status.HTTP_201_CREATED,
)
async def upload_attachment(
    task_id: int,
    file: UploadFile,
    user: CurrentUserDep,
    background_tasks: BackgroundTasks,
    service: AttachmentServiceDep,
) -> AttachmentRead:
    """Загрузка вложения к задаче (multipart-форма, поле file).

    Проверки: имя файла, расширение (исполняемые запрещены), размер.
    После сохранения запускается фоновая задача — логирование события.
    """
    return await service.create_attachment(task_id, file, user, background_tasks)


@router.get("/tasks/{task_id}/attachments", response_model=list[AttachmentRead])
async def list_attachments(
    task_id: int, service: AttachmentServiceDep
) -> list[AttachmentRead]:
    """Список вложений задачи (только метаданные)."""
    return await service.list_for_task(task_id)


@router.get("/attachments/{attachment_id}")
async def download_attachment(
    attachment_id: int, service: AttachmentServiceDep
) -> FileResponse:
    """Скачивание файла вложения с оригинальным именем."""
    attachment = await service.get_attachment(attachment_id)
    return FileResponse(
        path=attachment.file_path,
        media_type=attachment.content_type,
        filename=attachment.original_filename,
    )


@router.delete("/attachments/{attachment_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_attachment(
    attachment_id: int, user: CurrentUserDep, service: AttachmentServiceDep
) -> None:
    """Удаление вложения: загрузивший, владелец проекта или админ."""
    await service.delete_attachment(attachment_id, user)
