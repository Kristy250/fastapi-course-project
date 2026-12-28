"""Фоновые задачи: выполняются после отправки ответа клиенту.

В FastAPI для этого есть BackgroundTasks: маршрут добавляет функцию в
background_tasks.add_task(...), FastAPI вызывает её уже после того,
как ответ ушёл клиенту. Такие операции (логирование, уведомления,
обработка) не должны задерживать ответ.
"""

import os
from datetime import datetime

from app.core.config import settings


def log_upload_event(username: str, filename: str, size: int) -> None:
    """Логирует загрузку файла в logs/uploads.log.

    Каждая строка: время, пользователь, имя файла, размер в байтах.
    """
    os.makedirs(settings.log_dir, exist_ok=True)
    line = (
        f"{datetime.now():%Y-%m-%d %H:%M:%S} user={username} "
        f"file={filename} size={size}\n"
    )
    with open(
        os.path.join(settings.log_dir, "uploads.log"), "a", encoding="utf-8"
    ) as fh:
        fh.write(line)
