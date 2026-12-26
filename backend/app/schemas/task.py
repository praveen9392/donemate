from datetime import datetime

from app.models.task import ExecutionStatus, TaskPriority, TaskSource, TaskStatus
from pydantic import BaseModel, ConfigDict, Field


class TaskCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=255)
    description: str | None = None
    priority: TaskPriority = TaskPriority.MEDIUM
    status: TaskStatus = TaskStatus.PENDING
    due_date: datetime | None = None
    source: TaskSource = TaskSource.MANUAL
    parent_task_id: str | None = None
    urgency_score: int = Field(default=5, ge=1, le=10)
    importance_score: int = Field(default=5, ge=1, le=10)


class TaskUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=255)
    description: str | None = None
    priority: TaskPriority | None = None
    status: TaskStatus | None = None
    due_date: datetime | None = None
    urgency_score: int | None = Field(default=None, ge=1, le=10)
    importance_score: int | None = Field(default=None, ge=1, le=10)
    execution_status: ExecutionStatus | None = None
    progress: int | None = Field(default=None, ge=0, le=100)


class TaskResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    title: str
    description: str | None
    priority: TaskPriority
    status: TaskStatus
    due_date: datetime | None
    source: TaskSource
    parent_task_id: str | None = None
    urgency_score: int = 5
    importance_score: int = 5
    priority_score: float = 5.0
    execution_status: ExecutionStatus = ExecutionStatus.IDLE
    progress: int = 0
    created_at: datetime
    updated_at: datetime


class TaskHistoryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    task_id: str
    action: str
    execution_status: ExecutionStatus
    progress: int
    details: str | None = None
    created_at: datetime
