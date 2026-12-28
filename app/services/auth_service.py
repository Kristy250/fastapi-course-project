"""Сервис аутентификации: выдача и обновление пары токенов.

Сервис не зависит от БД: токены подписываются секретом из настроек.
Раньше эта логика была в маршруте — теперь маршрут только вызывает сервис.
"""

import logging

import jwt

from app.core.exceptions import UnauthorizedError
from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
)
from app.models.user import User
from app.schemas.auth import TokenResponse

logger = logging.getLogger("app.services.auth")


class AuthService:
    def issue_tokens(self, user: User) -> TokenResponse:
        """Пара access/refresh токенов для пользователя."""
        return TokenResponse(
            access_token=create_access_token(user.id),
            refresh_token=create_refresh_token(user.id),
        )

    def refresh(self, refresh_token: str) -> TokenResponse:
        """Обновляет пару токенов по refresh-токену; access не подходит (401)."""
        try:
            payload = decode_token(refresh_token)
        except jwt.ExpiredSignatureError:
            raise UnauthorizedError("Refresh token expired") from None
        except jwt.InvalidTokenError:
            raise UnauthorizedError("Invalid refresh token") from None
        if payload.get("type") != "refresh":
            raise UnauthorizedError("Refresh token expected")
        user_id = int(payload["sub"])
        logger.info("Tokens refreshed for user_id=%s", user_id)
        return TokenResponse(
            access_token=create_access_token(user_id),
            refresh_token=create_refresh_token(user_id),
        )
