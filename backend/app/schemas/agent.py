import enum
from datetime import datetime

from app.models.task import TaskPriority, TaskStatus
from app.schemas.task import TaskResponse
from pydantic import BaseModel, Field


class AgentIntent(str, enum.Enum):
    CREATE_TASK = "CREATE_TASK"
    UPDATE_TASK = "UPDATE_TASK"
    LIST_TASKS = "LIST_TASKS"
    PRIORITIZE_TASKS = "PRIORITIZE_TASKS"
    BREAKDOWN_TASK = "BREAKDOWN_TASK"
    EXECUTE_TASK = "EXECUTE_TASK"
    UNKNOWN = "UNKNOWN"


class ExtractedTaskItem(BaseModel):
    title: str = Field(..., min_length=1, max_length=255)
    description: str | None = None
    priority: TaskPriority = TaskPriority.MEDIUM
    due_date: datetime | None = None
    urgency_score: int = Field(default=5, ge=1, le=10)
    importance_score: int = Field(default=5, ge=1, le=10)


class TaskUpdateInstruction(BaseModel):
    task_query: str = Field(..., min_length=1, max_length=255)
    new_status: TaskStatus = TaskStatus.COMPLETED


class AgentLLMOutput(BaseModel):
    """Strict schema for validating LLM structured output."""

    intent: AgentIntent
    tasks_to_create: list[ExtractedTaskItem] = Field(default_factory=list)
    task_update: TaskUpdateInstruction | None = None
    target_task_query: str | None = None
    status_filter: TaskStatus | None = None
    assistant_message: str = Field(..., min_length=1)


class AssistantChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=2000)


class AssistantResponse(BaseModel):
    response: str
    intent: AgentIntent
    action: str
    tasks: list[TaskResponse] = Field(default_factory=list)
    needs_clarification: bool = False


class AssistantVoiceResponse(AssistantResponse):
    transcript: str
    language_code: str | None = None
