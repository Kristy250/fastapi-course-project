"""Настройки приложения. Значения берутся из переменных окружения (.env)."""

import os

from dotenv import load_dotenv

load_dotenv()

# По умолчанию — SQLite (файл app.db в корне проекта).
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite+aiosqlite:///./app.db")
APP_DEBUG = os.getenv("APP_DEBUG", "false").lower() == "true"
