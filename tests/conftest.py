"""Общие фикстуры pytest для интеграционных тестов API.

Ключевые решения:
- тесты работают против отдельной базы test.db — основная app.db
  не затрагивается;
- зависимость get_session переопределяется через app.dependency_overrides:
  маршруты приложения выполняются «как настоящие», но на тестовой базе;
- фикстура clean_database (autouse) пересоздаёт все таблицы перед каждым
  тестом — каждый тест начинается с чистого окружения;
- запросы идут через httpx.AsyncClient с ASGITransport: настоящие маршруты
  приложения без сетевого сокета.
"""

import os

import pytest
import pytest_asyncio

# Лимит размера файла уменьшаем для теста 413. ВАЖНО: настройки читаются
# при импорте app.core.config, поэтому переменную ставим до импорта приложения.
os.environ["MAX_FILE_SIZE_MB"] = "1"

from httpx import ASGITransport, AsyncClient  # noqa: E402
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine  # noqa: E402
from sqlalchemy.pool import NullPool  # noqa: E402

from app.db.base import Base  # noqa: E402
from app.db.session import get_session  # noqa: E402
from app.main import app  # noqa: E402

TEST_DATABASE_URL = "sqlite+aiosqlite:///./test.db"

# NullPool: каждое соединение открывается заново — безопасно при смене
# event loop между тестами
test_engine = create_async_engine(TEST_DATABASE_URL, poolclass=NullPool)
TestingSessionLocal = async_sessionmaker(test_engine, expire_on_commit=False)


async def override_get_session():
    """Подмена зависимости get_session: маршруты работают с test.db."""
    async with TestingSessionLocal() as session:
        yield session


app.dependency_overrides[get_session] = override_get_session

ADMIN_USER = {
    "username": "kristina",
    "email": "kristina@example.com",
    "password": "secret123",
}
REGULAR_USER = {
    "username": "bob",
    "email": "bob@example.com",
    "password": "hunter22",
}


@pytest_asyncio.fixture(autouse=True)
async def clean_database():
    """Чистое окружение перед каждым тестом: пересоздание всех таблиц."""
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)
    yield


@pytest_asyncio.fixture
async def client():
    """Клиент поверх ASGI-приложения: настоящие маршруты, без сокета."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as http:
        yield http


async def register(client, data):
    """Регистрация с проверкой, что она прошла (иначе тест прервётся)."""
    r = await client.post("/api/v1/auth/register", json=data)
    assert r.status_code == 201, r.text
    return r.json()


async def login(client, username, password):
    """Вход с проверкой; возвращает access-токен."""
    r = await client.post(
        "/api/v1/auth/login", json={"username": username, "password": password}
    )
    assert r.status_code == 200, r.text
    return r.json()["access_token"]


def auth(token):
    """Заголовок Authorization по токену."""
    return {"Authorization": f"Bearer {token}"}


@pytest_asyncio.fixture
async def admin_headers(client):
    """Заголовки первого пользователя (роль admin — первый регистрируется)."""
    await register(client, ADMIN_USER)
    token = await login(client, ADMIN_USER["username"], ADMIN_USER["password"])
    return auth(token)


@pytest_asyncio.fixture
async def user_headers(client, admin_headers):
    """Заголовки второго пользователя (обычная роль user)."""
    await register(client, REGULAR_USER)
    token = await login(client, REGULAR_USER["username"], REGULAR_USER["password"])
    return auth(token)


@pytest_asyncio.fixture
async def sample_task(client, admin_headers):
    """Проект с одной задачей, созданные владельцем."""
    r = await client.post(
        "/api/v1/projects", json={"name": "Диплом"}, headers=admin_headers
    )
    assert r.status_code == 201, r.text
    project = r.json()
    r = await client.post(
        f"/api/v1/projects/{project['id']}/tasks",
        json={"title": "Написать главу 1"},
        headers=admin_headers,
    )
    assert r.status_code == 201, r.text
    return {"project": project, "task": r.json()}
