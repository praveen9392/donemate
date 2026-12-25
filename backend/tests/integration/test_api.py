from fastapi.testclient import TestClient


def test_health_endpoint(client: TestClient) -> None:
    res = client.get("/api/v1/health")
    assert res.status_code == 200
    assert res.json() == {"status": "ok", "database": "connected"}


def test_task_crud_endpoints(client: TestClient) -> None:
    create_res = client.post(
        "/api/v1/tasks",
        json={"title": "Test API", "priority": "HIGH"},
    )
    assert create_res.status_code == 201
    task_id = create_res.json()["id"]

    list_res = client.get("/api/v1/tasks")
    assert list_res.status_code == 200
    assert len(list_res.json()) == 1

    patch_res = client.patch(
        f"/api/v1/tasks/{task_id}",
        json={"status": "COMPLETED"},
    )
    assert patch_res.status_code == 200
    assert patch_res.json()["status"] == "COMPLETED"

    del_res = client.delete(f"/api/v1/tasks/{task_id}")
    assert del_res.status_code == 204


def test_voice_transcribe_endpoint(client: TestClient) -> None:
    res = client.post(
        "/api/v1/voice/transcribe",
        files={"file": ("sample.wav", b"RIFF....WAVEfmt ", "audio/wav")},
    )
    assert res.status_code == 200
    assert "transcript" in res.json()


def test_voice_transcribe_invalid_format_and_empty(client: TestClient) -> None:
    bad_ext = client.post(
        "/api/v1/voice/transcribe",
        files={"file": ("notes.txt", b"hello", "text/plain")},
    )
    assert bad_ext.status_code == 400

    empty_audio = client.post(
        "/api/v1/voice/transcribe",
        files={"file": ("empty.wav", b"", "audio/wav")},
    )
    assert empty_audio.status_code == 400


def test_assistant_chat_empty_message_rejected(client: TestClient) -> None:
    res = client.post("/api/v1/assistant/chat", json={"message": ""})
    assert res.status_code == 422
