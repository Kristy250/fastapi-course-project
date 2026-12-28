"""Точка входа: приложение, логирование и единая обработка ошибок."""

import logging

from fastapi import FastAPI

from app import models  # noqa: F401 — импорт регистрирует ORM-модели у Base
from app.api.v1 import api_v1_router
from app.core.error_handlers import register_error_handlers
from app.core.logging import setup_logging

# Логирование настраивается до старта приложения: уровень — LOG_LEVEL из .env
setup_logging()
logger = logging.getLogger("app.main")

app = FastAPI(title="Task Manager API")

# Единый формат ошибок: {"error": {"code", "message", "details"}}
register_error_handlers(app)


@app.get("/health", tags=["health"])
def health() -> dict[str, str]:
    """Проверка живости приложения."""
    return {"status": "ok"}


app.include_router(api_v1_router, prefix="/api/v1")
logger.info("Application started: Task Manager API")
