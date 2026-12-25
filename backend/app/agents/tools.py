from sqlalchemy.orm import Session

from app.models.task import Task, TaskSource, TaskStatus
from app.schemas.agent import ExtractedTaskItem, TaskUpdateInstruction
from app.schemas.task import TaskCreate
from app.services.task_service import TaskService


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
