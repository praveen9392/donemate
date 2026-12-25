from sqlalchemy.orm import Session

from app.models.task import Task, TaskStatus
from app.repositories.task_repository import TaskRepository
from app.schemas.task import TaskCreate, TaskUpdate


class TaskNotFoundError(Exception):
    """Raised when a requested task does not exist."""


class AmbiguousTaskError(Exception):
    """Raised when a task query matches multiple tasks."""

    def __init__(self, message: str, matches: list[Task]) -> None:
        super().__init__(message)
        self.matches = matches


class TaskService:
    """Business logic for task management."""

    def __init__(self, db: Session) -> None:
        self.repo = TaskRepository(db)

    def create_task(self, payload: TaskCreate) -> Task:
        return self.repo.create(payload)

    def get_task(self, task_id: str) -> Task:
        task = self.repo.get_by_id(task_id)
        if task is None:
            raise TaskNotFoundError(f"Task '{task_id}' not found.")
        return task

    def list_tasks(self, status: TaskStatus | None = None) -> list[Task]:
        return self.repo.list_all(status=status)

    def update_task(self, task_id: str, payload: TaskUpdate) -> Task:
        task = self.get_task(task_id)
        return self.repo.update(task, payload)

    def delete_task(self, task_id: str) -> None:
        task = self.get_task(task_id)
        self.repo.delete(task)

    def find_and_update_by_query(
        self,
        query: str,
        new_status: TaskStatus,
    ) -> Task:
        """Find a single matching task by title query and update its status.

        Raises TaskNotFoundError if no match, or AmbiguousTaskError if multiple
        tasks match so the caller can ask the user for clarification.
        """
        matches = self.repo.search_by_title(query.strip())
        if not matches:
            raise TaskNotFoundError(f"No task matching '{query}' was found.")
        if len(matches) > 1:
            titles = ", ".join(f"'{t.title}'" for t in matches)
            raise AmbiguousTaskError(
                f"Multiple tasks match '{query}': {titles}. Please specify which one.",
                matches=matches,
            )
        return self.repo.update(matches[0], TaskUpdate(status=new_status))
