"""Базовый класс ORM-моделей SQLAlchemy."""

from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    """От него наследуются все модели проекта."""
