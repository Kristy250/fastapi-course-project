"""Тесты маршрутов проектов: создание, список, права владельца."""

PROJECTS_URL = "/api/v1/projects"


async def test_create_project_201(client, admin_headers):
    r = await client.post(PROJECTS_URL, json={"name": "Диплом"}, headers=admin_headers)
    assert r.status_code == 201, r.text
    data = r.json()
    assert data["name"] == "Диплом"
    # владелец берётся из токена, а не из тела
    assert data["owner_id"] > 0


async def test_create_project_without_token_401(client):
    r = await client.post(PROJECTS_URL, json={"name": "X"})
    assert r.status_code == 401


async def test_create_project_missing_name_422(client, admin_headers):
    r = await client.post(PROJECTS_URL, json={}, headers=admin_headers)
    assert r.status_code == 422


async def test_list_projects(client, admin_headers):
    await client.post(PROJECTS_URL, json={"name": "Диплом"}, headers=admin_headers)
    r = await client.get(PROJECTS_URL, headers=admin_headers)
    assert r.status_code == 200, r.text
    data = r.json()
    projects = data if isinstance(data, list) else data["items"]
    assert len(projects) == 1


async def test_get_project_with_tasks(client, sample_task, admin_headers):
    r = await client.get(
        f"{PROJECTS_URL}/{sample_task['project']['id']}", headers=admin_headers
    )
    assert r.status_code == 200, r.text
    titles = [task["title"] for task in r.json()["tasks"]]
    assert "Написать главу 1" in titles


async def test_update_project_by_owner_200(client, sample_task, admin_headers):
    r = await client.put(
        f"{PROJECTS_URL}/{sample_task['project']['id']}",
        json={"name": "Диплом 2.0"},
        headers=admin_headers,
    )
    assert r.status_code == 200, r.text
    assert r.json()["name"] == "Диплом 2.0"


async def test_update_foreign_project_403(client, sample_task, user_headers):
    r = await client.put(
        f"{PROJECTS_URL}/{sample_task['project']['id']}",
        json={"name": "Захват"},
        headers=user_headers,
    )
    assert r.status_code == 403


async def test_delete_project_by_owner_204(client, sample_task, admin_headers):
    # пустой проект удаляется владельцем (проект с задачами даёт 409)
    created = (
        await client.post(PROJECTS_URL, json={"name": "Пустой"}, headers=admin_headers)
    ).json()
    r = await client.delete(
        f"{PROJECTS_URL}/{created['id']}", headers=admin_headers
    )
    assert r.status_code == 204


async def test_delete_foreign_project_403(client, sample_task, user_headers):
    r = await client.delete(
        f"{PROJECTS_URL}/{sample_task['project']['id']}", headers=user_headers
    )
    assert r.status_code == 403


async def test_delete_project_with_tasks_409(client, sample_task, admin_headers):
    r = await client.delete(
        f"{PROJECTS_URL}/{sample_task['project']['id']}", headers=admin_headers
    )
    assert r.status_code == 409


async def test_unknown_project_404(client, admin_headers):
    r = await client.get(f"{PROJECTS_URL}/99999", headers=admin_headers)
    assert r.status_code == 404
