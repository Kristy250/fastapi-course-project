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

# Файлы (ЛР №6): лимит размера вложения задаётся в .env (в МиБ)
MAX_FILE_SIZE_MB = int(os.getenv("MAX_FILE_SIZE_MB", "5"))
MAX_FILE_SIZE = MAX_FILE_SIZE_MB * 1024 * 1024
UPLOAD_DIR = os.getenv("UPLOAD_DIR", "uploads")
LOG_DIR = os.getenv("LOG_DIR", "logs")
