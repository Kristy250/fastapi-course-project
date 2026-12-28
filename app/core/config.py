"""Настройки приложения: pydantic-settings.

Значения читаются из переменных окружения и файла .env. Переменные
окружения имеют приоритет над .env — на этом держатся тесты: conftest
ставит MAX_FILE_SIZE_MB=1 до импорта приложения, и он не перетирается
значением из .env.
"""

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Каждое поле читается из одноимённой переменной окружения (регистр не важен)."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # База данных
    database_url: str = "sqlite+aiosqlite:///./app.db"

    # Режим отладки
    app_debug: bool = False

    # Аутентификация (ЛР №5)
    secret_key: str = "dev-secret-change-me-in-production"
    token_algorithm: str = "HS256"
    access_token_expire_minutes: int = 30
    refresh_token_expire_days: int = 7

    # Файлы (ЛР №6)
    max_file_size_mb: int = 5
    upload_dir: str = "uploads"
    log_dir: str = "logs"

    # Логирование (ЛР №8)
    log_level: str = "INFO"

    @property
    def max_file_size(self) -> int:
        """Лимит размера вложения в байтах."""
        return self.max_file_size_mb * 1024 * 1024


@lru_cache
def get_settings() -> Settings:
    """Единственный экземпляр настроек на процесс."""
    return Settings()


settings = get_settings()
