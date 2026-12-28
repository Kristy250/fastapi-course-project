"""Маршруты аутентификации: регистрация, вход, обновление токенов."""

from fastapi import APIRouter, status

from app.api.deps import AuthServiceDep, UserServiceDep
from app.schemas.auth import LoginRequest, RefreshRequest, TokenResponse
from app.schemas.user import UserRead, UserRegister

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/register", response_model=UserRead, status_code=status.HTTP_201_CREATED)
async def register(data: UserRegister, service: UserServiceDep) -> UserRead:
    """Регистрация нового пользователя. Первый получает роль admin."""
    return await service.register_user(data)


@router.post("/login", response_model=TokenResponse)
async def login(
    data: LoginRequest, users: UserServiceDep, auth: AuthServiceDep
) -> TokenResponse:
    """Вход: пара access- и refresh-токенов при верных данных, 401 иначе."""
    user = await users.authenticate(data.username, data.password)
    return auth.issue_tokens(user)


@router.post("/refresh", response_model=TokenResponse)
async def refresh(data: RefreshRequest, service: AuthServiceDep) -> TokenResponse:
    """Обновляет пару токенов по refresh-токену; access-токен не подходит."""
    return service.refresh(data.refresh_token)
