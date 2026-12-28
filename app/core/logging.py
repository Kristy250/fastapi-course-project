"""Настройка логирования приложения.

Уровень задаётся переменной окружения LOG_LEVEL (по умолчанию INFO).
Логгеры именуются по слоям: app.services.*, app.api — так в логах
сразу видно, в каком слое произошло событие.
"""

import logging
import sys

from app.core.config import settings

_FORMAT = "%(asctime)s %(levelname)s %(name)s: %(message)s"


def setup_logging() -> None:
    """Настраивает вывод логов в stdout по уровню из настроек."""
    level = getattr(logging, settings.log_level.upper(), logging.INFO)
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(logging.Formatter(_FORMAT))
    root = logging.getLogger()
    root.handlers = [handler]
    root.setLevel(level)


def get_logger(name: str) -> logging.Logger:
    """Логгер слоя приложения, например get_logger("app.services.tasks")."""
    return logging.getLogger(name)
