"""Тесты маршрутов вложений: загрузка, проверки файлов, права."""

import os

ATTACHMENTS_OF = "/api/v1/tasks/{task_id}/attachments"
ATTACHMENT = "/api/v1/attachments/{attachment_id}"
DOC_TYPE = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"


async def test_upload_attachment_201(client, sample_task, admin_headers):
    url = ATTACHMENTS_OF.format(task_id=sample_task["task"]["id"])
    files = {"file": ("отчёт.docx", b"doc content", DOC_TYPE)}
    r = await client.post(url, files=files, headers=admin_headers)
    assert r.status_code == 201, r.text
    data = r.json()
    assert data["original_filename"] == "отчёт.docx"
    assert data["size"] == len(b"doc content")
    assert data["task_id"] == sample_task["task"]["id"]
    assert data["user_id"] > 0
    assert data["file_path"].startswith("uploads/")


async def test_upload_without_token_401(client, sample_task):
    url = ATTACHMENTS_OF.format(task_id=sample_task["task"]["id"])
    r = await client.post(url, files={"file": ("a.txt", b"x", "text/plain")})
    assert r.status_code == 401


async def test_upload_to_foreign_project_403(client, sample_task, user_headers):
    url = ATTACHMENTS_OF.format(task_id=sample_task["task"]["id"])
    files = {"file": ("hack.txt", b"x", "text/plain")}
    r = await client.post(url, files=files, headers=user_headers)
    assert r.status_code == 403


async def test_upload_to_free_task_by_any_user(client, admin_headers, user_headers):
    created = (
        await client.post("/api/v1/tasks", json={"title": "Свободная"}, headers=admin_headers)
    ).json()
    url = ATTACHMENTS_OF.format(task_id=created["id"])
    files = {"file": ("notes.txt", b"hello", "text/plain")}
    r = await client.post(url, files=files, headers=user_headers)
    assert r.status_code == 201, r.text


async def test_upload_executable_422(client, sample_task, admin_headers):
    url = ATTACHMENTS_OF.format(task_id=sample_task["task"]["id"])
    files = {"file": ("virus.exe", b"MMMM", "application/x-msdownload")}
    r = await client.post(url, files=files, headers=admin_headers)
    assert r.status_code == 422


async def test_upload_empty_file_422(client, sample_task, admin_headers):
    url = ATTACHMENTS_OF.format(task_id=sample_task["task"]["id"])
    files = {"file": ("empty.txt", b"", "text/plain")}
    r = await client.post(url, files=files, headers=admin_headers)
    assert r.status_code == 422


async def test_upload_too_large_413(client, sample_task, admin_headers):
    """Лимит в тестах — 1 МиБ (MAX_FILE_SIZE_MB=1 в conftest)."""
    url = ATTACHMENTS_OF.format(task_id=sample_task["task"]["id"])
    files = {"file": ("big.bin", b"x" * (1024 * 1024 + 1), "application/octet-stream")}
    r = await client.post(url, files=files, headers=admin_headers)
    assert r.status_code == 413


async def test_list_attachments(client, sample_task, admin_headers):
    url = ATTACHMENTS_OF.format(task_id=sample_task["task"]["id"])
    await client.post(url, files={"file": ("a.txt", b"a", "text/plain")}, headers=admin_headers)
    await client.post(url, files={"file": ("b.txt", b"b", "text/plain")}, headers=admin_headers)
    r = await client.get(url, headers=admin_headers)
    assert r.status_code == 200, r.text
    assert len(r.json()) == 2


async def test_download_attachment(client, sample_task, admin_headers):
    content = b"PK\x03\x04 payload"
    url = ATTACHMENTS_OF.format(task_id=sample_task["task"]["id"])
    created = (
        await client.post(
            url, files={"file": ("документ.docx", content, DOC_TYPE)}, headers=admin_headers
        )
    ).json()
    r = await client.get(ATTACHMENT.format(attachment_id=created["id"]), headers=admin_headers)
    assert r.status_code == 200, r.text
    assert r.content == content


async def test_delete_own_attachment_204(client, sample_task, admin_headers):
    url = ATTACHMENTS_OF.format(task_id=sample_task["task"]["id"])
    created = (
        await client.post(url, files={"file": ("t.txt", b"data", "text/plain")}, headers=admin_headers)
    ).json()
    r = await client.delete(
        ATTACHMENT.format(attachment_id=created["id"]), headers=admin_headers
    )
    assert r.status_code == 204
    # физический файл тоже удалён
    assert not os.path.isfile(created["file_path"])


async def test_delete_foreign_attachment_403(
    client, sample_task, admin_headers, user_headers
):
    url = ATTACHMENTS_OF.format(task_id=sample_task["task"]["id"])
    created = (
        await client.post(url, files={"file": ("t.txt", b"data", "text/plain")}, headers=admin_headers)
    ).json()
    r = await client.delete(
        ATTACHMENT.format(attachment_id=created["id"]), headers=user_headers
    )
    assert r.status_code == 403


async def test_unknown_attachment_404(client, admin_headers):
    r = await client.get(ATTACHMENT.format(attachment_id=99999), headers=admin_headers)
    assert r.status_code == 404


async def test_unknown_task_404(client, admin_headers):
    url = ATTACHMENTS_OF.format(task_id=99999)
    r = await client.post(url, files={"file": ("x.txt", b"x", "text/plain")}, headers=admin_headers)
    assert r.status_code == 404


async def test_upload_logs_event(client, sample_task, admin_headers):
    """Фоновая задача дописывает событие в logs/uploads.log."""
    url = ATTACHMENTS_OF.format(task_id=sample_task["task"]["id"])
    await client.post(
        url, files={"file": ("лог.txt", b"data", "text/plain")}, headers=admin_headers
    )
    with open("logs/uploads.log", encoding="utf-8") as fh:
        log = fh.read()
    assert "user=kristina" in log and "лог.txt" in log
