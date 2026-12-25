import httpx
import pytest
from sqlalchemy.orm import Session

from app.agents.task_agent import AgentValidationError, TaskAgent
from app.core.config import Settings
from app.models.task import TaskPriority, TaskSource, TaskStatus
from app.schemas.agent import AgentIntent
from app.schemas.task import TaskCreate, TaskUpdate
from app.services.sarvam_service import SarvamAPIError, SarvamService
from app.services.task_service import (
    AmbiguousTaskError,
    TaskNotFoundError,
    TaskService,
)


def test_task_service_create_and_update(db_session: Session) -> None:
    service = TaskService(db_session)
    task = service.create_task(
        TaskCreate(title="Write unit tests", priority=TaskPriority.HIGH)
    )
    assert task.id is not None
    assert task.status == TaskStatus.PENDING

    updated = service.update_task(task.id, TaskUpdate(status=TaskStatus.COMPLETED))
    assert updated.status == TaskStatus.COMPLETED


def test_task_service_invalid_id_raises(db_session: Session) -> None:
    service = TaskService(db_session)
    with pytest.raises(TaskNotFoundError):
        service.get_task("non-existent-id")


def test_task_service_ambiguous_reference_raises(db_session: Session) -> None:
    service = TaskService(db_session)
    service.create_task(TaskCreate(title="Prepare for AI interview"))
    service.create_task(TaskCreate(title="Prepare for HR interview"))

    with pytest.raises(AmbiguousTaskError) as exc_info:
        service.find_and_update_by_query("interview", TaskStatus.COMPLETED)
    assert len(exc_info.value.matches) == 2


def test_agent_invalid_llm_json_raises(db_session: Session) -> None:
    class BadSarvam(SarvamService):
        def chat_completion(self, system_prompt: str, user_message: str) -> str:
            return "not-json-at-all"

    agent = TaskAgent(db_session, sarvam_service=BadSarvam())
    with pytest.raises(AgentValidationError):
        agent.run("Create a task", source=TaskSource.TEXT)


def test_agent_intent_classification_mock(db_session: Session) -> None:
    agent = TaskAgent(db_session)
    res = agent.run(
        "Tomorrow I need to prepare for my AI interview and finish project documentation."
    )
    assert res.intent == AgentIntent.CREATE_TASK
    assert len(res.tasks) == 2


def test_sarvam_missing_api_key_raises() -> None:
    settings = Settings(use_mock_ai=False, sarvam_api_key="")
    service = SarvamService(settings=settings)
    with pytest.raises(SarvamAPIError, match="SARVAM_API_KEY"):
        service.chat_completion("sys", "hello")


def test_sarvam_timeout_raises(monkeypatch: pytest.MonkeyPatch) -> None:
    settings = Settings(use_mock_ai=False, sarvam_api_key="test-key")
    service = SarvamService(settings=settings)

    def mock_post(*args, **kwargs):
        raise httpx.TimeoutException("timed out")

    monkeypatch.setattr(httpx.Client, "post", mock_post)
    with pytest.raises(SarvamAPIError, match="timed out"):
        service.chat_completion("sys", "hello")
