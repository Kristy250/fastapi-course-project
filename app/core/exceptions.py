"""Доменные исключения приложения.

Сервисы не знают про HTTP: они выбрасывают исключения этого модуля,
а центральный обработчик (app/core/error_handlers.py) превращает их
в ответы в едином формате:

{"error": {"code": "not_found", "message": "Task not found", "details": {}}}
"""


class AppError(Exception):
    """Базовое исключение домена. Статус и код задают наследники."""

    status_code: int = 500
    code: str = "internal_error"

    def __init__(
        self, message: str | None = None, *, details: dict | list | None = None
    ) -> None:
        self.message = message or self.code
        self.details = details if details is not None else {}
        super().__init__(self.message)


class NotFoundError(AppError):
    """Объект не найден (404)."""

    status_code = 404
    code = "not_found"


class ForbiddenError(AppError):
    """Нет прав на действие (403)."""

    status_code = 403
    code = "forbidden"


class UnauthorizedError(AppError):
    """Не аутентифицирован или токен неверен (401)."""

    status_code = 401
    code = "unauthorized"


class ConflictError(AppError):
    """Конфликт данных: занято имя, проект с задачами (409)."""

    status_code = 409
    code = "conflict"


class ValidationError(AppError):
    """Бизнес-ошибка валидации: пустой файл, запрещённое расширение (422)."""

    status_code = 422
    code = "validation_error"


class PayloadTooLargeError(AppError):
    """Файл больше лимита (413)."""

    status_code = 413
    code = "payload_too_large"
