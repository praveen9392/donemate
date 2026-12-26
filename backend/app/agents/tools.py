from app.models.task import ExecutionStatus, Task, TaskSource, TaskStatus
from app.schemas.agent import ExtractedTaskItem, TaskUpdateInstruction
from app.schemas.task import TaskCreate
from app.services.task_service import TaskNotFoundError, TaskService
from sqlalchemy.orm import Session


class TaskTools:
    """Deterministic tool wrappers that delegate to TaskService."""

    def __init__(self, db: Session) -> None:
        self.service = TaskService(db)

    def create_tasks(
        self,
        items: list[ExtractedTaskItem],
        source: TaskSource,
    ) -> list[Task]:
        created: list[Task] = []
        for item in items:
            payload = TaskCreate(
                title=item.title,
                description=item.description,
                priority=item.priority,
                status=TaskStatus.PENDING,
                due_date=item.due_date,
                source=source,
                urgency_score=item.urgency_score,
                importance_score=item.importance_score,
            )
            created.append(self.service.create_task(payload))
        return created

    def update_task(self, instruction: TaskUpdateInstruction) -> Task:
        return self.service.find_and_update_by_query(
            query=instruction.task_query,
            new_status=instruction.new_status,
        )

    def list_tasks(self, status: TaskStatus | None = None) -> list[Task]:
        return self.service.list_tasks(status=status)

    def prioritize_tasks(self) -> list[Task]:
        return self.service.prioritize_tasks()

    def find_single_task(self, query: str) -> Task:
        matches = self.service.repo.search_by_title(query.strip())
        if not matches:
            raise TaskNotFoundError(f"No task matching '{query}' was found.")
        return matches[0]

    def create_subtasks(
        self,
        parent_task_id: str,
        subtask_titles: list[str],
        source: TaskSource = TaskSource.TEXT,
    ) -> list[Task]:
        return self.service.create_subtasks(
            parent_task_id=parent_task_id,
            subtask_titles=subtask_titles,
            source=source,
        )

    def execute_task(self, task_id: str) -> Task:
        """Execute a task using deterministic tool steps and record history."""
        task = self.service.get_task(task_id)
        self.service.record_execution(
            task_id=task.id,
            action="EXECUTION_STARTED",
            execution_status=ExecutionStatus.EXECUTING,
            progress=50,
            details=f"Agent started executing '{task.title}'.",
            task_status=TaskStatus.IN_PROGRESS,
        )
        completed = self.service.record_execution(
            task_id=task.id,
            action="EXECUTION_COMPLETED",
            execution_status=ExecutionStatus.COMPLETED,
            progress=100,
            details=f"Agent completed execution of '{task.title}'.",
            task_status=TaskStatus.COMPLETED,
        )
        return completed
