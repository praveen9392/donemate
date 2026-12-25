import enum
from datetime import datetime
from pydantic import BaseModel, Field

from app.models.task import TaskPriority, TaskStatus
from app.schemas.task import TaskResponse


class AgentIntent(str, enum.Enum):
    CREATE_TASK = "CREATE_TASK"
    UPDATE_TASK = "UPDATE_TASK"
    LIST_TASKS = "LIST_TASKS"
    UNKNOWN = "UNKNOWN"


class ExtractedTaskItem(BaseModel):
    title: str = Field(..., min_length=1, max_length=255)
    description: str | None = None
    priority: TaskPriority = TaskPriority.MEDIUM
    due_date: datetime | None = None


class TaskUpdateInstruction(BaseModel):
    task_query: str = Field(..., min_length=1, max_length=255)
    new_status: TaskStatus = TaskStatus.COMPLETED


class AgentLLMOutput(BaseModel):
    """Strict schema for validating LLM structured output."""

    intent: AgentIntent
    tasks_to_create: list[ExtractedTaskItem] = Field(default_factory=list)
    task_update: TaskUpdateInstruction | None = None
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
