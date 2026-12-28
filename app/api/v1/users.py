from typing import Annotated

from fastapi import APIRouter, Depends, status

from app.api.deps import get_user_service
from app.schemas.user import UserCreate, UserRead
from app.services.user_service import UserService

router = APIRouter(prefix="/users", tags=["users"])

UserServiceDep = Annotated[UserService, Depends(get_user_service)]


@router.get("", response_model=list[UserRead])
async def list_users(service: UserServiceDep) -> list[UserRead]:
    return await service.list_users()


@router.post("", response_model=UserRead, status_code=status.HTTP_201_CREATED)
async def create_user(data: UserCreate, service: UserServiceDep) -> UserRead:
    return await service.create_user(data)


@router.get("/{user_id}", response_model=UserRead)
async def get_user(user_id: int, service: UserServiceDep) -> UserRead:
    return await service.get_user(user_id)
