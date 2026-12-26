from app.models.task import (
    ExecutionStatus,
    Task,
    TaskHistory,
    TaskPriority,
    TaskSource,
    TaskStatus,
)
from app.repositories.task_repository import TaskRepository, compute_priority_score
from app.schemas.task import TaskCreate, TaskUpdate
from sqlalchemy.orm import Session


class TaskNotFoundError(Exception):
    """Raised when a requested task does not exist."""


class AmbiguousTaskError(Exception):
    """Raised when a task query matches multiple tasks."""

    def __init__(self, message: str, matches: list[Task]) -> None:
        super().__init__(message)
        self.matches = matches


def priority_from_score(score: float) -> TaskPriority:
    if score >= 7.5:
        return TaskPriority.HIGH
    if score >= 4.5:
        return TaskPriority.MEDIUM
    return TaskPriority.LOW


class TaskService:
    """Business logic for task management and execution tracking."""

    def __init__(self, db: Session) -> None:
        self.repo = TaskRepository(db)

    def create_task(self, payload: TaskCreate) -> Task:
        task = self.repo.create(payload)
        self.repo.add_history(
            task_id=task.id,
            action="TASK_CREATED",
            execution_status=task.execution_status,
            progress=task.progress,
            details=f"Created task '{task.title}'",
        )
        return task

    def get_task(self, task_id: str) -> Task:
        task = self.repo.get_by_id(task_id)
        if task is None:
            raise TaskNotFoundError(f"Task '{task_id}' not found.")
        return task

    def list_tasks(self, status: TaskStatus | None = None) -> list[Task]:
        return self.repo.list_all(status=status)

    def update_task(self, task_id: str, payload: TaskUpdate) -> Task:
        task = self.get_task(task_id)
        updated = self.repo.update(task, payload)
        self.repo.add_history(
            task_id=updated.id,
            action="TASK_UPDATED",
            execution_status=updated.execution_status,
            progress=updated.progress,
            details=f"Updated task '{updated.title}' (status={updated.status.value})",
        )
        return updated

    def delete_task(self, task_id: str) -> None:
        task = self.get_task(task_id)
        self.repo.delete(task)

    def find_and_update_by_query(
        self,
        query: str,
        new_status: TaskStatus,
    ) -> Task:
        """Find a single matching task by title query and update its status."""
        matches = self.repo.search_by_title(query.strip())
        if not matches:
            raise TaskNotFoundError(f"No task matching '{query}' was found.")
        if len(matches) > 1:
            titles = ", ".join(f"'{t.title}'" for t in matches)
            raise AmbiguousTaskError(
                f"Multiple tasks match '{query}': {titles}. Please specify which one.",
                matches=matches,
            )
        task = matches[0]
        progress = 100 if new_status == TaskStatus.COMPLETED else task.progress
        exec_status = (
            ExecutionStatus.COMPLETED
            if new_status == TaskStatus.COMPLETED
            else task.execution_status
        )
        return self.update_task(
            task.id,
            TaskUpdate(status=new_status, progress=progress, execution_status=exec_status),
        )

    def prioritize_tasks(self, scores: dict[str, tuple[int, int]] | None = None) -> list[Task]:
        """Prioritize tasks by urgency and importance scores."""
        tasks = self.repo.list_all()
        updated: list[Task] = []
        for task in tasks:
            urgency = task.urgency_score
            importance = task.importance_score
            if scores and task.id in scores:
                urgency, importance = scores[task.id]
            elif task.due_date is not None and urgency < 8:
                urgency = 8
            score = compute_priority_score(urgency, importance)
            new_priority = priority_from_score(score)
            t = self.repo.update(
                task,
                TaskUpdate(
                    urgency_score=urgency,
                    importance_score=importance,
                    priority=new_priority,
                ),
            )
            updated.append(t)
        updated.sort(key=lambda t: t.priority_score, reverse=True)
        return updated

    def create_subtasks(
        self,
        parent_task_id: str,
        subtask_titles: list[str],
        source: TaskSource = TaskSource.TEXT,
    ) -> list[Task]:
        parent = self.get_task(parent_task_id)
        created: list[Task] = []
        for title in subtask_titles:
            sub = self.create_task(
                TaskCreate(
                    title=title,
                    priority=parent.priority,
                    status=TaskStatus.PENDING,
                    source=source,
                    parent_task_id=parent.id,
                    urgency_score=parent.urgency_score,
                    importance_score=parent.importance_score,
                )
            )
            created.append(sub)
        self.repo.add_history(
            task_id=parent.id,
            action="SUBTASKS_CREATED",
            execution_status=ExecutionStatus.PLANNING,
            progress=parent.progress,
            details=f"Broken down into {len(created)} subtasks.",
        )
        return created

    def record_execution(
        self,
        task_id: str,
        action: str,
        execution_status: ExecutionStatus,
        progress: int,
        details: str | None = None,
        task_status: TaskStatus | None = None,
    ) -> Task:
        task = self.get_task(task_id)
        payload = TaskUpdate(
            execution_status=execution_status,
            progress=progress,
            status=task_status if task_status is not None else task.status,
        )
        updated = self.repo.update(task, payload)
        self.repo.add_history(
            task_id=updated.id,
            action=action,
            execution_status=execution_status,
            progress=progress,
            details=details,
        )
        return updated

    def get_task_history(self, task_id: str) -> list[TaskHistory]:
        self.get_task(task_id)
        return self.repo.get_history(task_id)
