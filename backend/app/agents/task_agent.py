import json

from app.agents.prompts import BREAKDOWN_SYSTEM_PROMPT, TASK_AGENT_SYSTEM_PROMPT
from app.agents.tools import TaskTools
from app.core.logging import logger
from app.models.task import Task, TaskSource
from app.schemas.agent import AgentIntent, AgentLLMOutput, AssistantResponse
from app.schemas.task import TaskResponse
from app.services.sarvam_service import SarvamAPIError, SarvamService
from app.services.task_service import AmbiguousTaskError, TaskNotFoundError
from pydantic import ValidationError
from sqlalchemy.orm import Session


class AgentValidationError(Exception):
    """Raised when the LLM output cannot be parsed or validated."""


class TaskAgent:
    """Agent Execution Engine: intent detection -> Pydantic validation -> tool execution."""

    def __init__(
        self,
        db: Session,
        sarvam_service: SarvamService | None = None,
    ) -> None:
        self.tools = TaskTools(db)
        self.sarvam = sarvam_service or SarvamService()

    def _strip_fences(self, raw_output: str) -> str:
        cleaned = raw_output.strip()
        if cleaned.startswith("```"):
            lines = cleaned.splitlines()
            if len(lines) >= 3:
                cleaned = "\n".join(lines[1:-1]).strip()
        return cleaned

    def _parse_and_validate(self, raw_output: str) -> AgentLLMOutput:
        cleaned = self._strip_fences(raw_output)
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

    def breakdown_task(
        self,
        task_id: str,
        source: TaskSource = TaskSource.TEXT,
    ) -> list[Task]:
        """Use Sarvam 105B to break a complex task into actionable subtasks."""
        parent = self.tools.service.get_task(task_id)
        prompt = f"Task: {parent.title}\nDescription: {parent.description or 'None'}"
        raw = self.sarvam.chat_completion(
            system_prompt=BREAKDOWN_SYSTEM_PROMPT,
            user_message=prompt,
        )
        cleaned = self._strip_fences(raw)
        try:
            data = json.loads(cleaned)
            subtasks = [str(s).strip() for s in data.get("subtasks", []) if str(s).strip()]
        except json.JSONDecodeError as exc:
            raise AgentValidationError("LLM returned invalid JSON for task breakdown.") from exc

        if not subtasks:
            raise AgentValidationError("LLM did not return any subtasks.")
        return self.tools.create_subtasks(parent.id, subtasks, source=source)

    def execute_task(self, task_id: str) -> Task:
        """Execute a task using TaskTools and record execution history."""
        return self.tools.execute_task(task_id)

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
                raise AgentValidationError("CREATE_TASK intent requires at least one task.")
            created = self.tools.create_tasks(parsed.tasks_to_create, source=source)
            return AssistantResponse(
                response=parsed.assistant_message,
                intent=parsed.intent,
                action="created_tasks",
                tasks=[TaskResponse.model_validate(t) for t in created],
            )

        if parsed.intent == AgentIntent.UPDATE_TASK:
            if parsed.task_update is None:
                raise AgentValidationError("UPDATE_TASK intent requires task_update details.")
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

        if parsed.intent == AgentIntent.PRIORITIZE_TASKS:
            prioritized = self.tools.prioritize_tasks()
            return AssistantResponse(
                response=f"Prioritized {len(prioritized)} task(s) by urgency and importance.",
                intent=parsed.intent,
                action="prioritized_tasks",
                tasks=[TaskResponse.model_validate(t) for t in prioritized],
            )

        if parsed.intent == AgentIntent.BREAKDOWN_TASK:
            if not parsed.target_task_query:
                raise AgentValidationError("BREAKDOWN_TASK intent requires target_task_query.")
            try:
                target = self.tools.find_single_task(parsed.target_task_query)
                subtasks = self.breakdown_task(target.id, source=source)
                return AssistantResponse(
                    response=f"Broke down '{target.title}' into {len(subtasks)} subtasks.",
                    intent=parsed.intent,
                    action="broke_down_task",
                    tasks=[TaskResponse.model_validate(t) for t in subtasks],
                )
            except TaskNotFoundError as exc:
                return AssistantResponse(
                    response=str(exc),
                    intent=parsed.intent,
                    action="task_not_found",
                    tasks=[],
                    needs_clarification=True,
                )

        if parsed.intent == AgentIntent.EXECUTE_TASK:
            if not parsed.target_task_query:
                raise AgentValidationError("EXECUTE_TASK intent requires target_task_query.")
            try:
                target = self.tools.find_single_task(parsed.target_task_query)
                executed = self.execute_task(target.id)
                return AssistantResponse(
                    response=f"Executed '{executed.title}' (progress: {executed.progress}%).",
                    intent=parsed.intent,
                    action="executed_task",
                    tasks=[TaskResponse.model_validate(executed)],
                )
            except TaskNotFoundError as exc:
                return AssistantResponse(
                    response=str(exc),
                    intent=parsed.intent,
                    action="task_not_found",
                    tasks=[],
                    needs_clarification=True,
                )

        return AssistantResponse(
            response=parsed.assistant_message,
            intent=AgentIntent.UNKNOWN,
            action="no_action",
            tasks=[],
            needs_clarification=True,
        )


__all__ = ["AgentValidationError", "SarvamAPIError", "TaskAgent"]
