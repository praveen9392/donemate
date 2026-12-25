import pytest
from fastapi.testclient import TestClient

from app.services.sarvam_service import SarvamAPIError, SarvamService


def test_e2e_scenario_1_voice_task_creation(client: TestClient) -> None:
    res = client.post(
        "/api/v1/assistant/voice",
        files={"file": ("voice.wav", b"RIFF....WAVEfmt ", "audio/wav")},
    )
    assert res.status_code == 200
    data = res.json()
    assert data["intent"] == "CREATE_TASK"
    assert len(data["tasks"]) == 2
    assert data["tasks"][0]["source"] == "VOICE"

    tasks_res = client.get("/api/v1/tasks")
    assert len(tasks_res.json()) == 2


def test_e2e_scenario_2_task_update(client: TestClient) -> None:
    client.post(
        "/api/v1/tasks",
        json={"title": "Finish project documentation", "priority": "MEDIUM"},
    )
    res = client.post(
        "/api/v1/assistant/chat",
        json={"message": "I have completed project documentation."},
    )
    assert res.status_code == 200
    data = res.json()
    assert data["intent"] == "UPDATE_TASK"
    assert data["tasks"][0]["status"] == "COMPLETED"


def test_e2e_scenario_3_list_pending_tasks(client: TestClient) -> None:
    client.post("/api/v1/tasks", json={"title": "Pending task 1", "status": "PENDING"})
    client.post("/api/v1/tasks", json={"title": "Done task", "status": "COMPLETED"})

    res = client.post(
        "/api/v1/assistant/chat",
        json={"message": "Show me all my pending tasks."},
    )
    assert res.status_code == 200
    data = res.json()
    assert data["intent"] == "LIST_TASKS"
    assert len(data["tasks"]) == 1
    assert data["tasks"][0]["title"] == "Pending task 1"


def test_e2e_scenario_4_ambiguous_task_clarification(client: TestClient) -> None:
    client.post("/api/v1/tasks", json={"title": "Technical interview preparation"})
    client.post("/api/v1/tasks", json={"title": "HR interview preparation"})

    res = client.post(
        "/api/v1/assistant/chat",
        json={"message": "I completed the interview preparation."},
    )
    assert res.status_code == 200
    data = res.json()
    assert data["needs_clarification"] is True
    assert data["action"] == "clarification_needed"
    # Ensure neither task was silently updated
    all_tasks = client.get("/api/v1/tasks").json()
    assert all(t["status"] == "PENDING" for t in all_tasks)


def test_e2e_scenario_5_sarvam_failure_handling(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def fail_llm(*args, **kwargs):
        raise SarvamAPIError("Simulated Sarvam API outage")

    monkeypatch.setattr(SarvamService, "chat_completion", fail_llm)
    res = client.post(
        "/api/v1/assistant/chat",
        json={"message": "Create a task to test failure"},
    )
    assert res.status_code == 502
    assert "Simulated Sarvam API outage" in res.json()["detail"]
