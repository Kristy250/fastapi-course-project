"""Пароли (bcrypt) и JWT-токены. Секрет и сроки берутся из настроек."""

from datetime import datetime, timedelta, timezone

import bcrypt
import jwt

from app.core.config import settings


def hash_password(password: str) -> str:
    """bcrypt-хэш с солью: в базе хранится только он, не пароль."""
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def verify_password(password: str, password_hash: str) -> bool:
    """Сравнивает пароль с хэшем."""
    return bcrypt.checkpw(
        password.encode("utf-8"), password_hash.encode("utf-8")
    )


def _create_token(user_id: int, token_type: str, expires_delta: timedelta) -> str:
    now = datetime.now(timezone.utc)
    payload = {
        "sub": str(user_id),
        "type": token_type,
        "iat": now,
        "exp": now + expires_delta,
    }
    return jwt.encode(payload, settings.secret_key, algorithm=settings.token_algorithm)


def create_access_token(user_id: int) -> str:
    """Access-токен: живёт ACCESS_TOKEN_EXPIRE_MINUTES минут."""
    return _create_token(
        user_id, "access", timedelta(minutes=settings.access_token_expire_minutes)
    )


def create_refresh_token(user_id: int) -> str:
    """Refresh-токен: живёт REFRESH_TOKEN_EXPIRE_DAYS дней."""
    return _create_token(user_id, "refresh", timedelta(days=settings.refresh_token_expire_days))


def decode_token(token: str) -> dict:
    """Декодирует токен: проверяет подпись и срок жизни.

    Бросает jwt.ExpiredSignatureError (истёк) или jwt.InvalidTokenError
    (неверная подпись/формат) — их перехватывают зависимости и сервисы.
    """
    return jwt.decode(token, settings.secret_key, algorithms=[settings.token_algorithm])
