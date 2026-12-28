"""Тесты маршрутов пользователей: /users/me, /users."""

USERS_URL = "/api/v1/users"
ME_URL = "/api/v1/users/me"


async def test_me_returns_current_user(client, admin_headers):
    r = await client.get(ME_URL, headers=admin_headers)
    assert r.status_code == 200, r.text
    assert r.json()["username"] == "kristina"


async def test_me_without_token_401(client):
    r = await client.get(ME_URL)
    assert r.status_code == 401


async def test_update_me(client, admin_headers):
    r = await client.put(
        ME_URL, json={"email": "new@example.com"}, headers=admin_headers
    )
    assert r.status_code == 200, r.text
    assert r.json()["email"] == "new@example.com"


async def test_update_me_duplicate_email_409(client, admin_headers, user_headers):
    r = await client.put(
        ME_URL, json={"email": "kristina@example.com"}, headers=user_headers
    )
    assert r.status_code == 409


async def test_users_list(client, admin_headers):
    r = await client.get(USERS_URL, headers=admin_headers)
    assert r.status_code == 200, r.text
    assert len(r.json()) >= 1


async def test_get_user_by_id(client, admin_headers):
    me = (await client.get(ME_URL, headers=admin_headers)).json()
    r = await client.get(f"{USERS_URL}/{me['id']}", headers=admin_headers)
    assert r.status_code == 200, r.text
    assert r.json()["id"] == me["id"]


async def test_unknown_user_404(client, admin_headers):
    r = await client.get(f"{USERS_URL}/99999", headers=admin_headers)
    assert r.status_code == 404
