"""Тесты маршрутов комментариев."""

COMMENT_URL = "/api/v1/tasks/{task_id}/comments"
ME_URL = "/api/v1/users/me"


async def test_create_comment_201(client, sample_task, user_headers):
    url = COMMENT_URL.format(task_id=sample_task["task"]["id"])
    r = await client.post(url, json={"content": "Полезно"}, headers=user_headers)
    assert r.status_code == 201, r.text


async def test_comment_author_from_token(client, sample_task, user_headers):
    """user_id из тела игнорируется — автор берётся из токена."""
    url = COMMENT_URL.format(task_id=sample_task["task"]["id"])
    r = await client.post(
        url, json={"content": "Полезно", "user_id": 999}, headers=user_headers
    )
    assert r.status_code == 201, r.text
    me = (await client.get(ME_URL, headers=user_headers)).json()
    assert r.json()["user_id"] == me["id"]


async def test_list_comments(client, sample_task, admin_headers, user_headers):
    url = COMMENT_URL.format(task_id=sample_task["task"]["id"])
    await client.post(url, json={"content": "Первый"}, headers=admin_headers)
    await client.post(url, json={"content": "Второй"}, headers=user_headers)
    r = await client.get(url, headers=admin_headers)
    assert r.status_code == 200, r.text
    assert len(r.json()) == 2


async def test_comment_without_token_401(client, sample_task):
    url = COMMENT_URL.format(task_id=sample_task["task"]["id"])
    r = await client.post(url, json={"content": "Анонимно"})
    assert r.status_code == 401


async def test_comment_unknown_task_404(client, admin_headers):
    r = await client.post(
        COMMENT_URL.format(task_id=99999), json={"content": "Куда?"}, headers=admin_headers
    )
    assert r.status_code == 404
