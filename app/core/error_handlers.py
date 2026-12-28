"""Центральная обработка ошибок: единый формат ответа об ошибке.

Любой ответ-ошибка API имеет вид:

{"error": {"code": "...", "message": "...", "details": {...}}}

Обрабатываются три источника ошибок:
- AppError — доменные исключения из сервисов (401/403/404/409/413/422);
- RequestValidationError — ошибки валидации входных данных Pydantic;
- StarletteHTTPException — прочие HTTP-ошибки каркаса.
"""

import logging

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.core.exceptions import AppError

logger = logging.getLogger("app.errors")

_STATUS_TO_CODE = {
    400: "bad_request",
    401: "unauthorized",
    403: "forbidden",
    404: "not_found",
    405: "method_not_allowed",
    409: "conflict",
    413: "payload_too_large",
    422: "validation_error",
    500: "internal_error",
}


def error_response(
    status_code: int, code: str, message: str, details: dict | list | None = None
) -> JSONResponse:
    """Единый конверт ошибки: {"error": {code, message, details}}."""
    headers = {"WWW-Authenticate": "Bearer"} if status_code == 401 else None
    return JSONResponse(
        status_code=status_code,
        content={"error": {"code": code, "message": message, "details": details or {}}},
        headers=headers,
    )


def register_error_handlers(app: FastAPI) -> None:
    """Подключает обработчики исключений к приложению."""

    @app.exception_handler(AppError)
    async def handle_app_error(request: Request, exc: AppError) -> JSONResponse:
        if exc.status_code >= 500:
            logger.error("%s: %s", exc.code, exc.message)
        else:
            logger.warning("%s: %s", exc.code, exc.message)
        return error_response(exc.status_code, exc.code, exc.message, exc.details)

    @app.exception_handler(RequestValidationError)
    async def handle_validation_error(
        request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        details = []
        for err in exc.errors():
            loc = [str(part) for part in err.get("loc", [])]
            field = ".".join(loc[1:]) or (loc[0] if loc else "body")
            details.append({"field": field, "message": err.get("msg", "invalid value")})
        return error_response(422, "validation_error", "Validation failed", details)

    @app.exception_handler(StarletteHTTPException)
    async def handle_http_exception(
        request: Request, exc: StarletteHTTPException
    ) -> JSONResponse:
        code = _STATUS_TO_CODE.get(exc.status_code, "http_error")
        return error_response(exc.status_code, code, str(exc.detail), {})
