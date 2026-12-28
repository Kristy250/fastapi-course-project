"""Тесты маршрутов задач: CRUD, права, фильтрация."""

TASKS_URL = "/api/v1/tasks"


async def test_create_task_in_project_201(client, sample_task, admin_headers):
    r = await client.post(
        f"/api/v1/projects/{sample_task['project']['id']}/tasks",
        json={"title": "Глава 2"},
        headers=admin_headers,
    )
    assert r.status_code == 201, r.text


async def test_create_free_task_201(client, admin_headers):
    r = await client.post(TASKS_URL, json={"title": "Свободная"}, headers=admin_headers)
    assert r.status_code == 201, r.text


async def test_create_task_without_token_401(client):
    r = await client.post(TASKS_URL, json={"title": "X"})
    assert r.status_code == 401


async def test_get_task(client, sample_task, admin_headers):
    r = await client.get(
        f"{TASKS_URL}/{sample_task['task']['id']}", headers=admin_headers
    )
    assert r.status_code == 200, r.text
    assert r.json()["title"] == "Написать главу 1"
    assert r.json()["status"] == "todo"


async def test_get_unknown_task_404(client, admin_headers):
    r = await client.get(f"{TASKS_URL}/99999", headers=admin_headers)
    assert r.status_code == 404


async def test_update_task_by_owner(client, sample_task, admin_headers):
    r = await client.put(
        f"{TASKS_URL}/{sample_task['task']['id']}",
        json={"title": "Написать главу 1 (ред.)", "status": "in_progress"},
        headers=admin_headers,
    )
    assert r.status_code == 200, r.text
    assert r.json()["status"] == "in_progress"


async def test_update_foreign_task_403(client, sample_task, user_headers):
    r = await client.put(
        f"{TASKS_URL}/{sample_task['task']['id']}",
        json={"title": "Взлом"},
        headers=user_headers,
    )
    assert r.status_code == 403


async def test_update_free_task_by_any_user(client, admin_headers, user_headers):
    created = (
        await client.post(TASKS_URL, json={"title": "Свободная"}, headers=admin_headers)
    ).json()
    r = await client.put(
        f"{TASKS_URL}/{created['id']}",
        json={"status": "done"},
        headers=user_headers,
    )
    assert r.status_code == 200, r.text


async def test_update_task_invalid_status_422(client, sample_task, admin_headers):
    r = await client.put(
        f"{TASKS_URL}/{sample_task['task']['id']}",
        json={"status": "закрыто"},
        headers=admin_headers,
    )
    assert r.status_code == 422


async def test_delete_task_204(client, sample_task, admin_headers):
    r = await client.delete(
        f"{TASKS_URL}/{sample_task['task']['id']}", headers=admin_headers
    )
    assert r.status_code == 204


async def test_delete_foreign_task_403(client, sample_task, user_headers):
    r = await client.delete(
        f"{TASKS_URL}/{sample_task['task']['id']}", headers=user_headers
    )
    assert r.status_code == 403


async def test_filter_tasks_by_status(client, admin_headers, sample_task):
    created = (
        await client.post(TASKS_URL, json={"title": "Вторая"}, headers=admin_headers)
    ).json()
    await client.put(
        f"{TASKS_URL}/{created['id']}",
        json={"status": "in_progress"},
        headers=admin_headers,
    )
    r = await client.get(TASKS_URL, params={"status": "in_progress"}, headers=admin_headers)
    assert r.status_code == 200, r.text
    data = r.json()
    items = data if isinstance(data, list) else data["items"]
    assert [task["status"] for task in items] == ["in_progress"]


async def test_tasks_without_token_401(client):
    r = await client.get(TASKS_URL)
    assert r.status_code == 401
