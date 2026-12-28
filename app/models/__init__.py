"""Все ORM-модели проекта. Импорт здесь нужен, чтобы SQLAlchemy видел модели."""

from app.models.attachment import Attachment  # noqa: F401
from app.models.comment import Comment  # noqa: F401
from app.models.project import Project  # noqa: F401
from app.models.tag import Tag  # noqa: F401
from app.models.task import Task, task_tag  # noqa: F401
from app.models.user import User  # noqa: F401
