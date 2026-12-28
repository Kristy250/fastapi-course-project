"""Установщик кода лабораторной работы №5: аутентификация и авторизация (JWT).

Запускать из корня проекта (рядом с alembic.ini):

    python lab05_apply.py
    alembic revision --autogenerate -m "add password hash and role to users"
    alembic upgrade head
    python -m uvicorn app.main:app --reload

Скрипт перезаписывает затронутые файлы версией с аутентификацией;
остальные файлы проекта (модели, миграции, alembic.ini) не трогает.
Если в .env ещё нет SECRET_KEY — добавь строку из .env.example:
это секрет, которым подписываются токены.
После проверки файл можно удалить: del lab05_apply.py
"""

import os

FILES = {}
FILES["requirements.txt"] = r'''fastapi>=0.115
uvicorn[standard]>=0.30
sqlalchemy>=2.0
aiosqlite>=0.19
alembic>=1.13
python-dotenv>=1.0
bcrypt>=4.1
pyjwt>=2.8
'''
FILES[".env.example"] = r'''DATABASE_URL=sqlite+aiosqlite:///./app.db
APP_DEBUG=true
# Секрет для подписи JWT: замени на случайную строку 32+ символов
SECRET_KEY=change-me-please-to-a-long-random-secret-string-2026
ACCESS_TOKEN_EXPIRE_MINUTES=30
REFRESH_TOKEN_EXPIRE_DAYS=7
'''
FILES["app/core/config.py"] = r'''"""Настройки приложения. Значения берутся из переменных окружения (.env)."""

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
'''
FILES["app/core/security.py"] = r'''"""Хэширование паролей (bcrypt) и выпуск/проверка JWT-токенов."""

from datetime import datetime, timedelta, timezone

import bcrypt
import jwt

from app.core.config import (
    ACCESS_TOKEN_EXPIRE_MINUTES,
    REFRESH_TOKEN_EXPIRE_DAYS,
    SECRET_KEY,
    TOKEN_ALGORITHM,
)


def hash_password(password: str) -> str:
    """Соль и хэш bcrypt: обратного восстановления пароля из хэша нет."""
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def verify_password(password: str, password_hash: str) -> bool:
    """Сравнивает пароль с сохранённым bcrypt-хэшем."""
    try:
        return bcrypt.checkpw(password.encode("utf-8"), password_hash.encode("utf-8"))
    except ValueError:
        # Хэш повреждён или отсутствует — вход невозможен
        return False


def _create_token(user_id: int, token_type: str, lifetime: timedelta) -> str:
    now = datetime.now(timezone.utc)
    payload = {
        "sub": str(user_id),
        "type": token_type,
        "iat": now,
        "exp": now + lifetime,
    }
    return jwt.encode(payload, SECRET_KEY, algorithm=TOKEN_ALGORITHM)


def create_access_token(user_id: int) -> str:
    return _create_token(user_id, "access", timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES))


def create_refresh_token(user_id: int) -> str:
    return _create_token(user_id, "refresh", timedelta(days=REFRESH_TOKEN_EXPIRE_DAYS))


def decode_token(token: str) -> dict:
    """Проверяет подпись и срок жизни; при ошибке бросает jwt.InvalidTokenError."""
    return jwt.decode(token, SECRET_KEY, algorithms=[TOKEN_ALGORITHM])
'''
FILES["app/models/user.py"] = r'''"""ORM-модель пользователя: таблица users."""

from datetime import datetime

from sqlalchemy import DateTime, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


class User(Base):
    """Пользователь системы: пароль в виде bcrypt-хэша и роль."""

    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    username: Mapped[str] = mapped_column(String(50), unique=True)
    email: Mapped[str] = mapped_column(String(120), unique=True)
    # Пароль хранится только как bcrypt-хэш. nullable — колонку добавляет
    # миграция ЛР №5, а у пользователей из прошлых лаб пароля нет
    password_hash: Mapped[str | None] = mapped_column(String(255), nullable=True)
    # Роли: admin, manager, user. Первый зарегистрированный получает admin,
    # иначе роль admin в системе не появилось бы ни у кого
    role: Mapped[str] = mapped_column(String(20), default="user", server_default="user")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)

    projects: Mapped[list["Project"]] = relationship(back_populates="owner")
    comments: Mapped[list["Comment"]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:
        return f"User(id={self.id!r}, username={self.username!r}, role={self.role!r})"
'''
FILES["app/schemas/user.py"] = r'''"""Pydantic-схемы пользователя."""

from datetime import datetime

from pydantic import BaseModel, Field


class UserRegister(BaseModel):
    """Данные регистрации (POST /auth/register)."""

    username: str = Field(min_length=3, max_length=50)
    email: str = Field(min_length=5, max_length=120)
    password: str = Field(min_length=6, max_length=128)


class UserUpdateMe(BaseModel):
    """Изменение своего профиля (PUT /users/me): поля необязательные."""

    username: str | None = Field(default=None, min_length=3, max_length=50)
    email: str | None = Field(default=None, min_length=5, max_length=120)


class UserRead(BaseModel):
    id: int
    username: str
    email: str
    role: str
    created_at: datetime | None = None
'''
FILES["app/schemas/auth.py"] = r'''"""Pydantic-схемы аутентификации."""

from pydantic import BaseModel


class LoginRequest(BaseModel):
    username: str
    password: str


class RefreshRequest(BaseModel):
    refresh_token: str


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
'''
FILES["app/schemas/comment.py"] = r'''"""Pydantic-схемы комментария."""

from datetime import datetime

from pydantic import BaseModel, Field

from app.schemas.user import UserRead


class CommentCreate(BaseModel):
    # С ЛР №5 автор комментария — текущий пользователь из токена,
    # в теле запроса больше не передаётся
    content: str = Field(min_length=1, max_length=1000)


class CommentRead(BaseModel):
    id: int
    content: str
    task_id: int
    user_id: int
    created_at: datetime | None = None
    user: UserRead | None = None
'''
FILES["app/schemas/project.py"] = r'''"""Pydantic-схемы проекта."""

from datetime import datetime

from pydantic import BaseModel, Field

from app.schemas.task import TaskRead


class ProjectCreate(BaseModel):
    # С ЛР №5 владельцем проекта становится текущий пользователь из токена,
    # owner_id из тела запроса больше не принимается
    name: str = Field(min_length=1, max_length=100)
    description: str | None = None


class ProjectUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=100)
    description: str | None = None


class ProjectRead(BaseModel):
    id: int
    name: str
    description: str | None
    owner_id: int
    created_at: datetime | None = None


class ProjectDetail(ProjectRead):
    """Проект вместе со списком его задач (жадная загрузка)."""

    tasks: list[TaskRead] = []
'''
FILES["app/services/user_service.py"] = r'''"""Сервис пользователей: регистрация, вход, профиль."""

from fastapi import HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import hash_password, verify_password
from app.models.user import User
from app.schemas.user import UserRead, UserRegister, UserUpdateMe


def user_to_read(user: User) -> UserRead:
    return UserRead(
        id=user.id,
        username=user.username,
        email=user.email,
        role=user.role,
        created_at=user.created_at,
    )


class UserService:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def list_users(self) -> list[UserRead]:
        result = await self._session.execute(select(User).order_by(User.id))
        return [user_to_read(user) for user in result.scalars().all()]

    async def get_user(self, user_id: int) -> UserRead:
        user = await self._session.get(User, user_id)
        if user is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="User not found"
            )
        return user_to_read(user)

    async def register_user(self, data: UserRegister) -> UserRead:
        """Регистрация: проверка уникальности, bcrypt-хэш пароля, роль.

        Первый зарегистрированный пользователь получает роль admin,
        остальные — user: иначе роль admin некому было бы выдать.
        """
        stmt = select(User).where(
            (User.username == data.username) | (User.email == data.email)
        )
        existing = (await self._session.execute(stmt)).scalar_one_or_none()
        if existing is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Username or email already taken",
            )
        total = await self._session.scalar(select(func.count()).select_from(User))
        role = "admin" if (total or 0) == 0 else "user"
        user = User(
            username=data.username,
            email=data.email,
            password_hash=hash_password(data.password),
            role=role,
        )
        self._session.add(user)
        await self._session.commit()
        await self._session.refresh(user)
        return user_to_read(user)

    async def authenticate(self, username: str, password: str) -> User:
        """Проверяет логин и пароль; при неудаче — 401."""
        stmt = select(User).where(User.username == username)
        user = (await self._session.execute(stmt)).scalar_one_or_none()
        # У пользователей из прошлых лаб пароля нет (password_hash null),
        # для них вход остаётся невозможным
        if user is None or not user.password_hash or not verify_password(
            password, user.password_hash
        ):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid username or password",
            )
        return user

    async def update_me(self, user: User, data: UserUpdateMe) -> UserRead:
        """Изменение своего профиля с проверкой уникальности."""
        changes = data.model_dump(exclude_unset=True, exclude_none=True)
        if not changes:
            return user_to_read(user)
        if "username" in changes and changes["username"] != user.username:
            taken = (
                await self._session.execute(
                    select(User).where(User.username == changes["username"])
                )
            ).scalar_one_or_none()
            if taken is not None:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT, detail="Username already taken"
                )
        if "email" in changes and changes["email"] != user.email:
            taken = (
                await self._session.execute(
                    select(User).where(User.email == changes["email"])
                )
            ).scalar_one_or_none()
            if taken is not None:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT, detail="Email already taken"
                )
        for field, value in changes.items():
            setattr(user, field, value)
        await self._session.commit()
        await self._session.refresh(user)
        return user_to_read(user)
'''
FILES["app/services/project_service.py"] = r'''"""Сервис проектов."""

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.project import Project
from app.models.task import Task
from app.models.user import User
from app.schemas.project import ProjectCreate, ProjectDetail, ProjectRead, ProjectUpdate
from app.services.task_service import task_to_read


def _to_read(project: Project) -> ProjectRead:
    return ProjectRead(
        id=project.id,
        name=project.name,
        description=project.description,
        owner_id=project.owner_id,
        created_at=project.created_at,
    )


class ProjectService:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def list_projects(self) -> list[ProjectRead]:
        result = await self._session.execute(select(Project).order_by(Project.id))
        return [_to_read(project) for project in result.scalars().all()]

    async def get_project(self, project_id: int) -> ProjectDetail:
        # Жадная загрузка в два уровня: задачи проекта и метки каждой задачи.
        # Два запроса вместо N+1 (по запросу на каждую задачу)
        stmt = (
            select(Project)
            .where(Project.id == project_id)
            .options(selectinload(Project.tasks).selectinload(Task.tags))
        )
        project = (await self._session.execute(stmt)).scalar_one_or_none()
        if project is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Project not found"
            )
        return ProjectDetail(
            id=project.id,
            name=project.name,
            description=project.description,
            owner_id=project.owner_id,
            created_at=project.created_at,
            tasks=[task_to_read(task) for task in project.tasks],
        )

    async def create_project(self, data: ProjectCreate, owner: User) -> ProjectRead:
        """Создание проекта: владелец — текущий пользователь из токена."""
        project = Project(
            name=data.name,
            description=data.description,
            owner_id=owner.id,
        )
        self._session.add(project)
        await self._session.commit()
        await self._session.refresh(project)
        return _to_read(project)

    @staticmethod
    def _ensure_can_manage(project: Project, user: User) -> None:
        """Изменять и удалять проект может владелец или admin."""
        if user.role != "admin" and project.owner_id != user.id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Only the project owner or an admin can do this",
            )

    async def update_project(
        self, project_id: int, data: ProjectUpdate, user: User
    ) -> ProjectRead:
        project = await self._session.get(Project, project_id)
        if project is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Project not found"
            )
        self._ensure_can_manage(project, user)
        for field, value in data.model_dump(exclude_unset=True).items():
            setattr(project, field, value)
        await self._session.commit()
        await self._session.refresh(project)
        return _to_read(project)

    async def delete_project(self, project_id: int, user: User) -> None:
        stmt = (
            select(Project)
            .where(Project.id == project_id)
            .options(selectinload(Project.tasks))
        )
        project = (await self._session.execute(stmt)).scalar_one_or_none()
        if project is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Project not found"
            )
        self._ensure_can_manage(project, user)
        if project.tasks:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Project has tasks; delete or move them first",
            )
        await self._session.delete(project)
        await self._session.commit()
'''
FILES["app/services/task_service.py"] = r'''"""Сервис задач: CRUD, пагинация, сортировка, фильтрация, метки, права."""

import math
from typing import Literal

from fastapi import HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.project import Project
from app.models.tag import Tag
from app.models.task import Task
from app.models.user import User
from app.schemas.page import Page
from app.schemas.tag import TagRead
from app.schemas.task import TaskCreate, TaskRead, TaskUpdate

# Допустимые поля сортировки: произвольное sort_by не приведёт к ошибке SQL
SortField = Literal["id", "title", "status", "created_at", "updated_at"]

_SORT_COLUMNS = {
    "id": Task.id,
    "title": Task.title,
    "status": Task.status,
    "created_at": Task.created_at,
    "updated_at": Task.updated_at,
}


def task_to_read(task: Task, *, tags: list[TagRead] | None = None) -> TaskRead:
    """Преобразует ORM-модель в схему ответа.

    Метки берутся из загруженной связи. Если список тегов не передан явно,
    связь должна быть загружена заранее (selectinload): в async-режиме
    SQLAlchemy не умеет догружать связи лениво.
    """
    if tags is None:
        tags = [TagRead(id=t.id, name=t.name) for t in task.tags]
    return TaskRead(
        id=task.id,
        title=task.title,
        description=task.description,
        status=task.status,
        created_at=task.created_at,
        updated_at=task.updated_at,
        project_id=task.project_id,
        tags=tags,
    )


class TaskService:
    """Операции с задачами. Работает через сессию БД текущего запроса."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def _get_loaded_task(self, task_id: int) -> Task:
        """Возвращает задачу с заранее загруженными метками (без N+1)."""
        stmt = select(Task).where(Task.id == task_id).options(selectinload(Task.tags))
        task = (await self._session.execute(stmt)).scalar_one_or_none()
        if task is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Task not found"
            )
        return task

    async def _ensure_can_modify(self, task: Task, user: User) -> None:
        """Права на изменение задачи (методичка ЛР №5).

        Задача внутри проекта — только владелец проекта или admin.
        Свободная задача вне проекта — любой аутентифицированный пользователь.
        """
        if task.project_id is None:
            return
        project = await self._session.get(Project, task.project_id)
        if project is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Project not found"
            )
        if user.role != "admin" and project.owner_id != user.id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Only the project owner or an admin can do this",
            )

    async def list_tasks(
        self,
        *,
        page: int,
        size: int,
        task_status: str | None,
        project_id: int | None,
        tag: str | None,
        sort_by: SortField,
        order: Literal["asc", "desc"],
    ) -> Page[TaskRead]:
        """Список задач: пагинация + сортировка + фильтрация."""
        stmt = select(Task)
        if task_status is not None:
            stmt = stmt.where(Task.status == task_status)
        if project_id is not None:
            stmt = stmt.where(Task.project_id == project_id)
        if tag:
            # Фильтр по метке: соединение с tags, distinct убирает дубли
            stmt = stmt.join(Task.tags).where(Tag.name == tag).distinct()

        # Общее количество считаем до сортировки и смещения страницы
        total = await self._session.scalar(
            select(func.count()).select_from(stmt.subquery())
        )
        total = total or 0

        column = _SORT_COLUMNS[sort_by]
        stmt = stmt.order_by(column.desc() if order == "desc" else column.asc())
        stmt = stmt.options(selectinload(Task.tags))
        stmt = stmt.offset((page - 1) * size).limit(size)

        rows = (await self._session.execute(stmt)).scalars().unique().all()
        pages = (total + size - 1) // size if total else 0
        return Page(
            items=[task_to_read(task) for task in rows],
            total=total,
            page=page,
            size=size,
            pages=pages,
        )

    async def get_task(self, task_id: int) -> TaskRead:
        task = await self._get_loaded_task(task_id)
        return task_to_read(task)

    async def create_task(self, data: TaskCreate) -> TaskRead:
        """Задача без проекта (project_id можно добавить позже)."""
        task = Task(title=data.title, description=data.description, status=data.status)
        self._session.add(task)
        await self._session.commit()
        await self._session.refresh(task)
        # У новой задачи меток ещё нет; связь не трогаем, чтобы не вызвать
        # ленивую загрузку в async-режиме
        return task_to_read(task, tags=[])

    async def create_in_project(self, project_id: int, data: TaskCreate) -> TaskRead:
        project = await self._session.get(Project, project_id)
        if project is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Project not found"
            )
        task = Task(
            title=data.title,
            description=data.description,
            status=data.status,
            project_id=project_id,
        )
        self._session.add(task)
        await self._session.commit()
        await self._session.refresh(task)
        return task_to_read(task, tags=[])

    async def update_task(self, task_id: int, data: TaskUpdate, user: User) -> TaskRead:
        task = await self._get_loaded_task(task_id)
        await self._ensure_can_modify(task, user)
        for field, value in data.model_dump(exclude_unset=True).items():
            setattr(task, field, value)
        await self._session.commit()
        await self._session.refresh(task)
        return task_to_read(task)

    async def delete_task(self, task_id: int, user: User) -> None:
        task = await self._get_loaded_task(task_id)
        await self._ensure_can_modify(task, user)
        # Комментарии задачи удалятся каскадом (cascade="all, delete-orphan")
        await self._session.delete(task)
        await self._session.commit()

    async def add_tag(self, task_id: int, tag_name: str) -> TaskRead:
        """Привязывает метку к задаче; создаёт метку, если её ещё нет."""
        task = await self._get_loaded_task(task_id)
        stmt = select(Tag).where(Tag.name == tag_name)
        tag = (await self._session.execute(stmt)).scalar_one_or_none()
        if tag is None:
            tag = Tag(name=tag_name)
            self._session.add(tag)
        if tag not in task.tags:
            task.tags.append(tag)
        await self._session.commit()
        await self._session.refresh(task)
        return task_to_read(task)
'''
FILES["app/services/comment_service.py"] = r'''"""Сервис комментариев."""

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.comment import Comment
from app.models.task import Task
from app.models.user import User
from app.schemas.comment import CommentCreate, CommentRead
from app.schemas.user import UserRead


def _to_read(comment: Comment) -> CommentRead:
    user = comment.user
    return CommentRead(
        id=comment.id,
        content=comment.content,
        task_id=comment.task_id,
        user_id=comment.user_id,
        created_at=comment.created_at,
        user=UserRead(
            id=user.id,
            username=user.username,
            email=user.email,
            role=user.role,
            created_at=user.created_at,
        ) if user is not None else None,
    )


class CommentService:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def _require_task(self, task_id: int) -> None:
        task = await self._session.get(Task, task_id)
        if task is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Task not found"
            )

    async def list_comments(self, task_id: int) -> list[CommentRead]:
        await self._require_task(task_id)
        # Жадная загрузка автора: один запрос на всех, а не по запросу
        # на каждый комментарий (N+1)
        stmt = (
            select(Comment)
            .where(Comment.task_id == task_id)
            .order_by(Comment.id)
            .options(selectinload(Comment.user))
        )
        rows = (await self._session.execute(stmt)).scalars().all()
        return [_to_read(comment) for comment in rows]

    async def create_comment(
        self, task_id: int, data: CommentCreate, user: User
    ) -> CommentRead:
        """Создание комментария: автор — текущий пользователь из токена."""
        await self._require_task(task_id)
        comment = Comment(content=data.content, task_id=task_id, user_id=user.id)
        self._session.add(comment)
        await self._session.commit()
        await self._session.refresh(comment)
        return _to_read(comment)
'''
FILES["app/api/deps.py"] = r'''"""Общие зависимости API: сервисы и текущий пользователь."""

from typing import Annotated

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import decode_token
from app.db.session import get_session
from app.models.user import User
from app.services.comment_service import CommentService
from app.services.project_service import ProjectService
from app.services.task_service import TaskService
from app.services.user_service import UserService

SessionDep = Annotated[AsyncSession, Depends(get_session)]

# Схема безопасности: в Swagger появляется кнопка Authorize,
# куда вставляется access-токен из POST /api/v1/auth/login
bearer_scheme = HTTPBearer(auto_error=False)


def _unauthorized(detail: str) -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail=detail,
        headers={"WWW-Authenticate": "Bearer"},
    )


async def get_current_user(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer_scheme)],
    session: SessionDep,
) -> User:
    """Зависимость: аутентифицированный пользователь из access-токена.

    Проверяет заголовок Authorization: Bearer <token>, подпись и срок
    жизни токена, затем загружает пользователя из базы.
    """
    if credentials is None:
        raise _unauthorized("Not authenticated")
    try:
        payload = decode_token(credentials.credentials)
    except jwt.ExpiredSignatureError:
        raise _unauthorized("Token expired") from None
    except jwt.InvalidTokenError:
        raise _unauthorized("Invalid token") from None
    if payload.get("type") != "access":
        raise _unauthorized("Access token expected")
    user = await session.get(User, int(payload["sub"]))
    if user is None:
        raise _unauthorized("User no longer exists")
    return user


CurrentUserDep = Annotated[User, Depends(get_current_user)]


async def require_admin(user: CurrentUserDep) -> User:
    """Зависимость: доступ только для роли admin."""
    if user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, detail="Admin role required"
        )
    return user


AdminUserDep = Annotated[User, Depends(require_admin)]


async def get_task_service(session: SessionDep) -> TaskService:
    """Зависимость: сервис задач поверх сессии БД текущего запроса."""
    return TaskService(session)


async def get_user_service(session: SessionDep) -> UserService:
    """Зависимость: сервис пользователей."""
    return UserService(session)


async def get_project_service(session: SessionDep) -> ProjectService:
    """Зависимость: сервис проектов."""
    return ProjectService(session)


async def get_comment_service(session: SessionDep) -> CommentService:
    """Зависимость: сервис комментариев."""
    return CommentService(session)
'''
FILES["app/api/v1/auth.py"] = r'''"""Маршруты аутентификации: регистрация, вход, обновление токенов."""

from typing import Annotated

import jwt
from fastapi import APIRouter, Depends, HTTPException, status

from app.api.deps import get_user_service
from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
)
from app.schemas.auth import LoginRequest, RefreshRequest, TokenResponse
from app.schemas.user import UserRead, UserRegister
from app.services.user_service import UserService

router = APIRouter(prefix="/auth", tags=["auth"])

UserServiceDep = Annotated[UserService, Depends(get_user_service)]


@router.post("/register", response_model=UserRead, status_code=status.HTTP_201_CREATED)
async def register(data: UserRegister, service: UserServiceDep) -> UserRead:
    """Регистрация нового пользователя. Первый получает роль admin."""
    return await service.register_user(data)


@router.post("/login", response_model=TokenResponse)
async def login(data: LoginRequest, service: UserServiceDep) -> TokenResponse:
    """Вход: пара access- и refresh-токенов при верных данных, 401 иначе."""
    user = await service.authenticate(data.username, data.password)
    return TokenResponse(
        access_token=create_access_token(user.id),
        refresh_token=create_refresh_token(user.id),
    )


@router.post("/refresh", response_model=TokenResponse)
async def refresh(data: RefreshRequest) -> TokenResponse:
    """Обновляет пару токенов по refresh-токену; access-токен не подходит."""
    try:
        payload = decode_token(data.refresh_token)
    except jwt.ExpiredSignatureError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="Refresh token expired"
        ) from None
    except jwt.InvalidTokenError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid refresh token"
        ) from None
    if payload.get("type") != "refresh":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="Refresh token expected"
        )
    user_id = int(payload["sub"])
    return TokenResponse(
        access_token=create_access_token(user_id),
        refresh_token=create_refresh_token(user_id),
    )
'''
FILES["app/api/v1/users.py"] = r'''from typing import Annotated

from fastapi import APIRouter, Depends

from app.api.deps import CurrentUserDep, get_user_service
from app.schemas.user import UserRead, UserUpdateMe
from app.services.user_service import UserService, user_to_read

router = APIRouter(prefix="/users", tags=["users"])

UserServiceDep = Annotated[UserService, Depends(get_user_service)]

# Маршруты /users/me объявлены раньше /users/{user_id},
# иначе слово "me" распарсится как user_id и вернётся 422


@router.get("/me", response_model=UserRead)
async def get_me(user: CurrentUserDep) -> UserRead:
    """Свой профиль: пользователь из access-токена."""
    return user_to_read(user)


@router.put("/me", response_model=UserRead)
async def update_me(
    data: UserUpdateMe, user: CurrentUserDep, service: UserServiceDep
) -> UserRead:
    """Изменение своего профиля (username и/или email)."""
    return await service.update_me(user, data)


@router.get("", response_model=list[UserRead])
async def list_users(service: UserServiceDep) -> list[UserRead]:
    return await service.list_users()


@router.get("/{user_id}", response_model=UserRead)
async def get_user(user_id: int, service: UserServiceDep) -> UserRead:
    return await service.get_user(user_id)
'''
FILES["app/api/v1/projects.py"] = r'''from typing import Annotated

from fastapi import APIRouter, Depends, status

from app.api.deps import CurrentUserDep, get_project_service, get_task_service
from app.schemas.project import ProjectCreate, ProjectDetail, ProjectRead, ProjectUpdate
from app.schemas.task import TaskCreate, TaskRead
from app.services.project_service import ProjectService
from app.services.task_service import TaskService

router = APIRouter(prefix="/projects", tags=["projects"])

ProjectServiceDep = Annotated[ProjectService, Depends(get_project_service)]
TaskServiceDep = Annotated[TaskService, Depends(get_task_service)]


@router.get("", response_model=list[ProjectRead])
async def list_projects(service: ProjectServiceDep) -> list[ProjectRead]:
    return await service.list_projects()


@router.post("", response_model=ProjectRead, status_code=status.HTTP_201_CREATED)
async def create_project(
    data: ProjectCreate, user: CurrentUserDep, service: ProjectServiceDep
) -> ProjectRead:
    """Создание проекта: владелец — текущий пользователь из токена."""
    return await service.create_project(data, user)


@router.get("/{project_id}", response_model=ProjectDetail)
async def get_project(project_id: int, service: ProjectServiceDep) -> ProjectDetail:
    return await service.get_project(project_id)


@router.put("/{project_id}", response_model=ProjectRead)
async def update_project(
    project_id: int,
    data: ProjectUpdate,
    user: CurrentUserDep,
    service: ProjectServiceDep,
) -> ProjectRead:
    """Изменение проекта: владелец или админ (иначе 403)."""
    return await service.update_project(project_id, data, user)


@router.delete("/{project_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_project(
    project_id: int, user: CurrentUserDep, service: ProjectServiceDep
) -> None:
    """Удаление проекта: владелец или админ; с задачами — 409."""
    await service.delete_project(project_id, user)


@router.post(
    "/{project_id}/tasks",
    response_model=TaskRead,
    status_code=status.HTTP_201_CREATED,
)
async def create_task_in_project(
    project_id: int, data: TaskCreate, service: TaskServiceDep
) -> TaskRead:
    return await service.create_in_project(project_id, data)
'''
FILES["app/api/v1/tasks.py"] = r'''from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Query, status

from app.api.deps import CurrentUserDep, get_task_service
from app.schemas.page import Page
from app.schemas.task import TaskCreate, TaskRead, TaskStatus, TaskUpdate
from app.services.task_service import SortField, TaskService

router = APIRouter(prefix="/tasks", tags=["tasks"])

TaskServiceDep = Annotated[TaskService, Depends(get_task_service)]


@router.get("", response_model=Page[TaskRead])
async def list_tasks(
    service: TaskServiceDep,
    page: int = Query(default=1, ge=1),
    size: int = Query(default=10, ge=1, le=100),
    status: TaskStatus | None = Query(default=None),
    project_id: int | None = Query(default=None),
    tag: str | None = Query(default=None, min_length=1, max_length=50),
    sort_by: SortField = Query(default="created_at"),
    order: Literal["asc", "desc"] = Query(default="desc"),
) -> Page[TaskRead]:
    return await service.list_tasks(
        page=page,
        size=size,
        task_status=status,
        project_id=project_id,
        tag=tag,
        sort_by=sort_by,
        order=order,
    )


@router.get("/{task_id}", response_model=TaskRead)
async def get_task(task_id: int, service: TaskServiceDep) -> TaskRead:
    return await service.get_task(task_id)


@router.post("", response_model=TaskRead, status_code=status.HTTP_201_CREATED)
async def create_task(data: TaskCreate, service: TaskServiceDep) -> TaskRead:
    return await service.create_task(data)


@router.put("/{task_id}", response_model=TaskRead)
async def update_task(
    task_id: int, data: TaskUpdate, user: CurrentUserDep, service: TaskServiceDep
) -> TaskRead:
    """Изменение задачи: владелец проекта или админ (для задач в проекте)."""
    return await service.update_task(task_id, data, user)


@router.delete("/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_task(
    task_id: int, user: CurrentUserDep, service: TaskServiceDep
) -> None:
    """Удаление задачи: владелец проекта или админ (для задач в проекте)."""
    await service.delete_task(task_id, user)
'''
FILES["app/api/v1/tags.py"] = r'''from typing import Annotated

from fastapi import APIRouter, Depends

from app.api.deps import get_task_service
from app.schemas.tag import TagCreate
from app.schemas.task import TaskRead
from app.services.task_service import TaskService

router = APIRouter(tags=["tags"])

TaskServiceDep = Annotated[TaskService, Depends(get_task_service)]


@router.post("/tasks/{task_id}/tags", response_model=TaskRead)
async def add_tag(task_id: int, data: TagCreate, service: TaskServiceDep) -> TaskRead:
    """Привязывает метку к задаче (создаёт метку, если её ещё нет)."""
    return await service.add_tag(task_id, data.name)
'''
FILES["app/api/v1/comments.py"] = r'''from typing import Annotated

from fastapi import APIRouter, Depends, status

from app.api.deps import CurrentUserDep, get_comment_service
from app.schemas.comment import CommentCreate, CommentRead
from app.services.comment_service import CommentService

router = APIRouter(tags=["comments"])

CommentServiceDep = Annotated[CommentService, Depends(get_comment_service)]


@router.post(
    "/tasks/{task_id}/comments",
    response_model=CommentRead,
    status_code=status.HTTP_201_CREATED,
)
async def create_comment(
    task_id: int, data: CommentCreate, user: CurrentUserDep, service: CommentServiceDep
) -> CommentRead:
    """Автор комментария — текущий пользователь из токена."""
    return await service.create_comment(task_id, data, user)


@router.get("/tasks/{task_id}/comments", response_model=list[CommentRead])
async def list_comments(task_id: int, service: CommentServiceDep) -> list[CommentRead]:
    return await service.list_comments(task_id)
'''
FILES["app/api/v1/__init__.py"] = r'''"""Сборка всех маршрутов версии API v1."""

from fastapi import APIRouter, Depends

from app.api.deps import get_current_user
from app.api.v1 import auth, comments, projects, tags, tasks, users

api_v1_router = APIRouter()

# Аутентификация доступна всем; остальные маршруты защищены:
# без access-токена FastAPI вернёт 401 Not authenticated
api_v1_router.include_router(auth.router)
for module in (users, projects, tasks, tags, comments):
    api_v1_router.include_router(
        module.router, dependencies=[Depends(get_current_user)]
    )
'''
FILES["README.md"] = r'''# Task Manager API

Учебный сквозной проект по дисциплине «Веб-программирование» на FastAPI.

## Что сделано в лабораторной №5

Добавлены аутентификация (JWT) и авторизация по ролям.

- Пароли хранятся только в виде bcrypt-хэша (app/core/security.py): при регистрации hash_password считает хэш с солью, при входе verify_password сравнивает пароль с хэшем.
- JWT-токены подписываются секретом SECRET_KEY из .env (алгоритм HS256). Внутри токена: sub — id пользователя, type — access или refresh, iat и exp — время выпуска и срок жизни. Access живёт 30 минут, refresh — 7 дней.
- POST /api/v1/auth/register — регистрация (пароль от 6 символов; короткий пароль — 422, занятые username/email — 409). Первый зарегистрированный пользователь получает роль admin, остальные — user.
- POST /api/v1/auth/login — вход по username и паролю; неверные данные — 401. В ответе access_token, refresh_token, token_type.
- POST /api/v1/auth/refresh — обновляет пару токенов по refresh-токену; access-токен не подходит (401).
- GET /api/v1/users/me — свой профиль; PUT /api/v1/users/me — изменение username/email с проверкой уникальности (409 при занятых).
- Зависимость get_current_user (app/api/deps.py): читает заголовок Authorization: Bearer <token>, декодирует токен, проверяет подпись и срок жизни, загружает пользователя. Все маршруты, кроме /api/v1/auth/*, защищены: без токена — 401.
- Роли admin / manager / user и правила доступа: создание проекта — любой аутентифицированный (он же владелец); изменение и удаление проекта — владелец или admin (403 иначе); изменение и удаление задачи внутри проекта — владелец проекта или admin; свободные задачи вне проекта — любой аутентифицированный; автор комментария — текущий пользователь, поле user_id из тела больше не принимается.
- POST /api/v1/users заменён регистрацией /api/v1/auth/register: у пользователя теперь есть пароль.

Как проверить в Swagger UI: зарегистрироваться, войти, скопировать access_token, нажать Authorize и вставить токен — после этого все запросы идут от этого пользователя.

## Запуск

```bash
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
alembic upgrade head
python -m uvicorn app.main:app --reload
```

Swagger UI: http://127.0.0.1:8000/docs

После обновления кода:

```bash
alembic revision --autogenerate -m "add password hash and role to users"
alembic upgrade head
```

## API (v1)

| Метод | Маршрут | Назначение |
|---|---|---|
| POST | /api/v1/auth/register | регистрация (201; первый пользователь — admin) |
| POST | /api/v1/auth/login | вход: access и refresh токены |
| POST | /api/v1/auth/refresh | обновление токенов |
| GET | /api/v1/users/me | свой профиль (нужен токен) |
| PUT | /api/v1/users/me | изменение своего профиля |
| GET | /api/v1/users | список пользователей |
| GET | /api/v1/users/{id} | пользователь по идентификатору |
| GET | /api/v1/projects | список проектов |
| POST | /api/v1/projects | создание проекта (владелец — из токена) |
| GET | /api/v1/projects/{id} | проект вместе с задачами |
| PUT | /api/v1/projects/{id} | обновление (владелец или админ, иначе 403) |
| DELETE | /api/v1/projects/{id} | удаление (владелец или админ; с задачами — 409) |
| POST | /api/v1/projects/{id}/tasks | создание задачи в проекте (201) |
| GET | /api/v1/tasks | список задач: пагинация, фильтрация, сортировка |
| GET | /api/v1/tasks/{id} | задача по идентификатору (с метками) |
| POST | /api/v1/tasks | создание задачи без проекта (201) |
| PUT | /api/v1/tasks/{id} | обновление (владелец проекта или админ) |
| DELETE | /api/v1/tasks/{id} | удаление (владелец проекта или админ) |
| POST | /api/v1/tasks/{id}/tags | привязка метки к задаче |
| POST | /api/v1/tasks/{id}/comments | комментарий; автор — из токена (201) |
| GET | /api/v1/tasks/{id}/comments | комментарии задачи |

## Что сделано в лабораторной №4

Расширена модель данных: добавлены сущности User, Project, Tag, Comment, между ними настроены связи.

- Связи: User 1—M Project (владелец), Project 1—M Task, Task 1—M Comment, User 1—M Comment, Task M—M Tag (промежуточная таблица task_tag).
- Миграция 3: создание таблиц users, projects, tags, task_tag, comments и поля project_id у tasks.
- Пагинация: GET /api/v1/tasks?page=1&size=10 возвращает {items, total, page, size, pages}.
- Сортировка: GET /api/v1/tasks?sort_by=created_at&order=desc (допустимые поля: id, title, status, created_at, updated_at).
- Фильтрация: по статусу (?status=in_progress), по проекту (?project_id=1), по метке (?tag=backend).
- Проблема N+1 решена жадной загрузкой (selectinload): метки задач, авторы комментариев и задачи проекта достаются одним дополнительным запросом, а не по запросу на каждый элемент.
- Задачи создаются в проекте: POST /api/v1/projects/{project_id}/tasks; удалить проект с задачами нельзя (409) — сначала нужно удалить задачи.

## Что сделано в лабораторной №3

Подключён Alembic: структура базы данных теперь меняется только миграциями, вручную схему не трогаем.

- Alembic инициализирован, конфигурация в `alembic.ini`, подключение — `migrations/env.py` (асинхронный движок, URL из переменной окружения `DATABASE_URL`).
- Миграция 1: создание таблицы `tasks` (id, title, description).
- Миграция 2: добавлены поля `status` (todo / in_progress / done / archived), `created_at`, `updated_at`.
- Автосоздание таблиц при старте приложения убрано: схему создаёт команда `alembic upgrade head`.
- Откат проверен: `alembic downgrade -1` убирает добавленные поля, повторный `upgrade head` возвращает их.

## Что сделано в лабораторной №2

Подключена база данных (SQLite) через SQLAlchemy 2.0, хранилище в памяти из ЛР №1 удалено.

## Что сделано в лабораторной №1

Создан базовый REST API для работы с задачами: каркас FastAPI, CRUD-маршруты, хранилище в памяти, проверка кодов ответов (200/201/204/404/422) в Swagger UI.
'''


def main() -> None:
    for relpath, content in FILES.items():
        path = relpath.replace("/", os.sep)
        directory = os.path.dirname(path)
        if directory:
            os.makedirs(directory, exist_ok=True)
        with open(path, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(content)
        print("записан:", relpath)


if __name__ == "__main__":
    main()
