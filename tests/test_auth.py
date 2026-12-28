"""Тесты аутентификации: регистрация, вход, обновление токенов."""

REGISTER_URL = "/api/v1/auth/register"
LOGIN_URL = "/api/v1/auth/login"
REFRESH_URL = "/api/v1/auth/refresh"

USER_A = {"username": "alice", "email": "a@example.com", "password": "secret123"}
USER_B = {"username": "bob", "email": "b@example.com", "password": "hunter22"}


async def test_register_returns_201(client):
    r = await client.post(REGISTER_URL, json=USER_A)
    assert r.status_code == 201, r.text
    data = r.json()
    assert data["username"] == USER_A["username"]
    assert "id" in data
    # пароль и хэш не возвращаются наружу
    assert "password" not in data and "password_hash" not in data


async def test_first_registered_user_is_admin(client):
    r = await client.post(REGISTER_URL, json=USER_A)
    assert r.status_code == 201, r.text
    assert r.json()["role"] == "admin"


async def test_second_registered_user_is_user(client):
    await client.post(REGISTER_URL, json=USER_A)
    r = await client.post(REGISTER_URL, json=USER_B)
    assert r.status_code == 201, r.text
    assert r.json()["role"] == "user"


async def test_duplicate_username_409(client):
    await client.post(REGISTER_URL, json=USER_A)
    r = await client.post(
        REGISTER_URL, json={**USER_B, "username": USER_A["username"]}
    )
    assert r.status_code == 409


async def test_duplicate_email_409(client):
    await client.post(REGISTER_URL, json=USER_A)
    r = await client.post(REGISTER_URL, json={**USER_B, "email": USER_A["email"]})
    assert r.status_code == 409


async def test_short_password_422(client):
    r = await client.post(REGISTER_URL, json={**USER_A, "password": "12"})
    assert r.status_code == 422


async def test_register_missing_email_422(client):
    r = await client.post(
        REGISTER_URL, json={"username": "x", "password": "secret123"}
    )
    assert r.status_code == 422


async def test_login_returns_tokens(client):
    await client.post(REGISTER_URL, json=USER_A)
    r = await client.post(
        LOGIN_URL,
        json={"username": USER_A["username"], "password": USER_A["password"]},
    )
    assert r.status_code == 200, r.text
    data = r.json()
    assert data["token_type"] == "bearer"
    assert data["access_token"]
    assert data["refresh_token"]


async def test_login_wrong_password_401(client):
    await client.post(REGISTER_URL, json=USER_A)
    r = await client.post(
        LOGIN_URL, json={"username": USER_A["username"], "password": "wrongpass"}
    )
    assert r.status_code == 401


async def test_login_unknown_user_401(client):
    r = await client.post(
        LOGIN_URL, json={"username": "ghost", "password": "whatever1"}
    )
    assert r.status_code == 401


async def test_refresh_returns_new_tokens(client):
    await client.post(REGISTER_URL, json=USER_A)
    tokens = (
        await client.post(
            LOGIN_URL,
            json={"username": USER_A["username"], "password": USER_A["password"]},
        )
    ).json()
    r = await client.post(
        REFRESH_URL, json={"refresh_token": tokens["refresh_token"]}
    )
    assert r.status_code == 200, r.text
    assert r.json()["access_token"]


async def test_refresh_rejects_access_token_401(client):
    await client.post(REGISTER_URL, json=USER_A)
    tokens = (
        await client.post(
            LOGIN_URL,
            json={"username": USER_A["username"], "password": USER_A["password"]},
        )
    ).json()
    r = await client.post(REFRESH_URL, json={"refresh_token": tokens["access_token"]})
    assert r.status_code == 401
