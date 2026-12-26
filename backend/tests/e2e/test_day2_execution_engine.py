import json
from io import BytesIO

from openpyxl import Workbook, load_workbook


def test_day2_prioritize_tasks_by_urgency_and_importance(client):
    r1 = client.post(
        "/api/v1/tasks",
        json={"title": "Low urgency task", "urgency_score": 2, "importance_score": 3},
    )
    r2 = client.post(
        "/api/v1/tasks",
        json={"title": "Critical prod fix", "urgency_score": 10, "importance_score": 9},
    )
    assert r1.status_code == 201
    assert r2.status_code == 201

    res = client.post("/api/v1/tasks/prioritize")
    assert res.status_code == 200
    tasks = res.json()
    assert len(tasks) >= 2
    assert tasks[0]["title"] == "Critical prod fix"
    assert tasks[0]["priority"] == "HIGH"
    assert tasks[0]["priority_score"] >= 9.0


def test_day2_breakdown_task_into_subtasks(client, monkeypatch):
    monkeypatch.setattr(
        "app.services.sarvam_service.SarvamService.chat_completion",
        lambda self, system_prompt, user_message: json.dumps(
            {
                "subtasks": [
                    "Draft outline",
                    "Collect Q4 metrics",
                    "Review with team",
                ]
            }
        ),
    )

    parent = client.post("/api/v1/tasks", json={"title": "Prepare Q4 board deck"}).json()
    res = client.post(f"/api/v1/tasks/{parent['id']}/breakdown")
    assert res.status_code == 200
    subtasks = res.json()
    assert len(subtasks) == 3
    assert all(st["parent_task_id"] == parent["id"] for st in subtasks)

    history = client.get(f"/api/v1/tasks/{parent['id']}/history").json()
    assert any(h["action"] == "SUBTASKS_CREATED" for h in history)


def test_day2_execute_task_and_track_history(client):
    task = client.post("/api/v1/tasks", json={"title": "Send weekly status report"}).json()
    res = client.post(f"/api/v1/tasks/{task['id']}/execute")
    assert res.status_code == 200
    executed = res.json()
    assert executed["execution_status"] == "COMPLETED"
    assert executed["progress"] == 100
    assert executed["status"] == "COMPLETED"

    history_res = client.get(f"/api/v1/tasks/{task['id']}/history")
    assert history_res.status_code == 200
    actions = [h["action"] for h in history_res.json()]
    assert "TASK_CREATED" in actions
    assert "EXECUTION_STARTED" in actions
    assert "EXECUTION_COMPLETED" in actions


def test_day2_excel_natural_language_preview_and_approval(client, monkeypatch):
    wb = Workbook()
    ws = wb.active
    ws.title = "Sheet1"
    ws["A1"] = "Item"
    ws["B1"] = "Budget"
    ws["A2"] = "Cloud"
    ws["B2"] = "1000"
    buf = BytesIO()
    wb.save(buf)
    buf.seek(0)

    monkeypatch.setattr(
        "app.services.sarvam_service.SarvamService.chat_completion",
        lambda self, system_prompt, user_message: json.dumps(
            {
                "summary": "Update Cloud budget in B2 to 1500",
                "changes": [{"sheet": "Sheet1", "cell": "B2", "new_value": "1500"}],
            }
        ),
    )

    preview_res = client.post(
        "/api/v1/excel/preview",
        files={
            "file": (
                "budget.xlsx",
                buf.getvalue(),
                "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            )
        },
        data={"instruction": "Update Cloud budget to 1500"},
    )
    assert preview_res.status_code == 200
    preview = preview_res.json()
    assert preview["requires_approval"] is True
    assert preview["changes"][0]["old_value"] == "1000"
    assert preview["changes"][0]["new_value"] == "1500"

    approve_res = client.post(
        "/api/v1/excel/approve",
        json={"preview_id": preview["preview_id"], "approved": True},
    )
    assert approve_res.status_code == 200
    executed = approve_res.json()
    assert executed["status"] == "EXECUTED"
    assert executed["applied_changes"] == 1

    # Verify the saved workbook actually has the updated value
    from app.api.routes.excel import EXCEL_UPLOAD_DIR

    updated_wb = load_workbook(EXCEL_UPLOAD_DIR / "budget.xlsx")
    assert updated_wb["Sheet1"]["B2"].value == "1500"


def test_day2_voice_based_task_update_with_saaras(client, monkeypatch):
    client.post("/api/v1/tasks", json={"title": "Buy groceries"})

    monkeypatch.setattr(
        "app.services.sarvam_service.SarvamService.transcribe_audio",
        lambda self, audio_bytes, filename, content_type, language_code="unknown": {
            "transcript": "Mark buy groceries as completed",
            "language_code": "en-IN",
        },
    )
    monkeypatch.setattr(
        "app.services.sarvam_service.SarvamService.chat_completion",
        lambda self, system_prompt, user_message: json.dumps(
            {
                "intent": "UPDATE_TASK",
                "tasks_to_create": [],
                "task_update": {
                    "task_query": "groceries",
                    "new_status": "COMPLETED",
                },
                "target_task_query": None,
                "status_filter": None,
                "assistant_message": "Marked Buy groceries as completed.",
            }
        ),
    )

    res = client.post(
        "/api/v1/assistant/voice",
        files={"file": ("update.wav", b"RIFFfakewav", "audio/wav")},
    )
    assert res.status_code == 200
    data = res.json()
    assert data["transcript"] == "Mark buy groceries as completed"
    assert data["action"] == "updated_task"
    assert data["tasks"][0]["status"] == "COMPLETED"
    assert data["tasks"][0]["progress"] == 100
