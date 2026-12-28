from typing import Annotated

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
