"""Сборка всех маршрутов версии API v1."""

from fastapi import APIRouter

from app.api.v1 import comments, projects, tags, tasks, users

api_v1_router = APIRouter()
api_v1_router.include_router(users.router)
api_v1_router.include_router(projects.router)
api_v1_router.include_router(tasks.router)
api_v1_router.include_router(tags.router)
api_v1_router.include_router(comments.router)
