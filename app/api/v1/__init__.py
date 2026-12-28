"""Сборка всех маршрутов версии API v1."""

from fastapi import APIRouter, Depends

from app.api.deps import get_current_user
from app.api.v1 import attachments, auth, comments, projects, tags, tasks, users

api_v1_router = APIRouter()

# Аутентификация доступна всем; остальные маршруты защищены:
# без access-токена FastAPI вернёт 401 Not authenticated
api_v1_router.include_router(auth.router)
for module in (users, projects, tasks, tags, comments, attachments):
    api_v1_router.include_router(
        module.router, dependencies=[Depends(get_current_user)]
    )
