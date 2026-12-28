"""Настройки приложения. Значения берутся из переменных окружения (.env)."""

import os

from dotenv import load_dotenv

load_dotenv()

# По умолчанию — SQLite (файл app.db в корне проекта).
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite+aiosqlite:///./app.db")
APP_DEBUG = os.getenv("APP_DEBUG", "false").lower() == "true"

# Аутентификация (ЛР №5)
SECRET_KEY = os.getenv("SECRET_KEY", "dev-secret-change-me-in-production")
TOKEN_ALGORITHM = os.getenv("TOKEN_ALGORITHM", "HS256")
ACCESS_TOKEN_EXPIRE_MINUTES = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "30"))
REFRESH_TOKEN_EXPIRE_DAYS = int(os.getenv("REFRESH_TOKEN_EXPIRE_DAYS", "7"))
