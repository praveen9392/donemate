import json

from pydantic import ValidationError
from sqlalchemy.orm import Session

from app.agents.prompts import TASK_AGENT_SYSTEM_PROMPT
from app.agents.tools import TaskTools
from app.core.logging import logger
from app.models.task import TaskSource
from app.schemas.agent import AgentIntent, AgentLLMOutput, AssistantResponse
from app.schemas.task import TaskResponse
from app.services.sarvam_service import SarvamAPIError, SarvamService
from app.services.task_service import AmbiguousTaskError, TaskNotFoundError


class AgentValidationError(Exception):
    """Raised when the LLM output cannot be parsed or validated."""


class TaskAgent:
    """Single-agent orchestrator: intent detection -> Pydantic validation -> tool execution."""

    def __init__(
        self,
        db: Session,
        sarvam_service: SarvamService | None = None,
    ) -> None:
        self.tools = TaskTools(db)
        self.sarvam = sarvam_service or SarvamService()

    def _parse_and_validate(self, raw_output: str) -> AgentLLMOutput:
        cleaned = raw_output.strip()
        if cleaned.startswith("```"):
            lines = cleaned.splitlines()
            if len(lines) >= 3:
                cleaned = "\n".join(lines[1:-1]).strip()

        try:
            data = json.loads(cleaned)
        except json.JSONDecodeError as exc:
            logger.warning("LLM returned invalid JSON")
            raise AgentValidationError("LLM returned invalid JSON.") from exc

        try:
            return AgentLLMOutput.model_validate(data)
        except ValidationError as exc:
            logger.warning("LLM output failed Pydantic validation: %s", exc)
            raise AgentValidationError("LLM output failed schema validation.") from exc

    def run(
        self,
        user_message: str,
        source: TaskSource = TaskSource.TEXT,
    ) -> AssistantResponse:
        if not user_message or not user_message.strip():
            raise ValueError("User message cannot be empty.")

        raw_llm_output = self.sarvam.chat_completion(
            system_prompt=TASK_AGENT_SYSTEM_PROMPT,
            user_message=user_message.strip(),
        )
        parsed = self._parse_and_validate(raw_llm_output)

        if parsed.intent == AgentIntent.CREATE_TASK:
            if not parsed.tasks_to_create:
                raise AgentValidationError(
                    "CREATE_TASK intent requires at least one task."
                )
            created = self.tools.create_tasks(parsed.tasks_to_create, source=source)
            return AssistantResponse(
                response=parsed.assistant_message,
                intent=parsed.intent,
                action="created_tasks",
                tasks=[TaskResponse.model_validate(t) for t in created],
            )

        if parsed.intent == AgentIntent.UPDATE_TASK:
            if parsed.task_update is None:
                raise AgentValidationError(
                    "UPDATE_TASK intent requires task_update details."
                )
            try:
                updated = self.tools.update_task(parsed.task_update)
                return AssistantResponse(
                    response=f"Updated '{updated.title}' to {updated.status.value}.",
                    intent=parsed.intent,
                    action="updated_task",
                    tasks=[TaskResponse.model_validate(updated)],
                )
            except AmbiguousTaskError as exc:
                return AssistantResponse(
                    response=str(exc),
                    intent=parsed.intent,
                    action="clarification_needed",
                    tasks=[TaskResponse.model_validate(t) for t in exc.matches],
                    needs_clarification=True,
                )
            except TaskNotFoundError as exc:
                return AssistantResponse(
                    response=str(exc),
                    intent=parsed.intent,
                    action="task_not_found",
                    tasks=[],
                    needs_clarification=True,
                )

        if parsed.intent == AgentIntent.LIST_TASKS:
            tasks = self.tools.list_tasks(status=parsed.status_filter)
            return AssistantResponse(
                response=f"Found {len(tasks)} task(s).",
                intent=parsed.intent,
                action="listed_tasks",
                tasks=[TaskResponse.model_validate(t) for t in tasks],
            )

        return AssistantResponse(
            response=parsed.assistant_message,
            intent=AgentIntent.UNKNOWN,
            action="no_action",
            tasks=[],
            needs_clarification=True,
        )
