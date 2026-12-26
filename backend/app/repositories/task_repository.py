from app.models.task import ExecutionStatus, Task, TaskHistory, TaskStatus
from app.schemas.task import TaskCreate, TaskUpdate
from sqlalchemy import select
from sqlalchemy.orm import Session


def compute_priority_score(urgency: int, importance: int) -> float:
    return round(urgency * 0.6 + importance * 0.4, 2)


class TaskRepository:
    """Data access layer for Task and TaskHistory entities."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def create(self, payload: TaskCreate) -> Task:
        score = compute_priority_score(payload.urgency_score, payload.importance_score)
        task = Task(
            title=payload.title,
            description=payload.description,
            priority=payload.priority,
            status=payload.status,
            due_date=payload.due_date,
            source=payload.source,
            parent_task_id=payload.parent_task_id,
            urgency_score=payload.urgency_score,
            importance_score=payload.importance_score,
            priority_score=score,
        )
        self.db.add(task)
        self.db.commit()
        self.db.refresh(task)
        return task

    def get_by_id(self, task_id: str) -> Task | None:
        return self.db.get(Task, task_id)

    def list_all(self, status: TaskStatus | None = None) -> list[Task]:
        stmt = select(Task).order_by(Task.priority_score.desc(), Task.created_at.desc())
        if status is not None:
            stmt = stmt.where(Task.status == status)
        return list(self.db.scalars(stmt).all())

    def list_subtasks(self, parent_task_id: str) -> list[Task]:
        stmt = (
            select(Task)
            .where(Task.parent_task_id == parent_task_id)
            .order_by(Task.created_at.asc())
        )
        return list(self.db.scalars(stmt).all())

    def search_by_title(self, query: str) -> list[Task]:
        stmt = select(Task).where(Task.title.ilike(f"%{query}%")).order_by(Task.created_at.desc())
        return list(self.db.scalars(stmt).all())

    def update(self, task: Task, payload: TaskUpdate) -> Task:
        update_data = payload.model_dump(exclude_unset=True)
        for field, value in update_data.items():
            setattr(task, field, value)
        if "urgency_score" in update_data or "importance_score" in update_data:
            task.priority_score = compute_priority_score(
                task.urgency_score,
                task.importance_score,
            )
        self.db.add(task)
        self.db.commit()
        self.db.refresh(task)
        return task

    def delete(self, task: Task) -> None:
        self.db.delete(task)
        self.db.commit()

    def add_history(
        self,
        task_id: str,
        action: str,
        execution_status: ExecutionStatus,
        progress: int,
        details: str | None = None,
    ) -> TaskHistory:
        entry = TaskHistory(
            task_id=task_id,
            action=action,
            execution_status=execution_status,
            progress=progress,
            details=details,
        )
        self.db.add(entry)
        self.db.commit()
        self.db.refresh(entry)
        return entry

    def get_history(self, task_id: str) -> list[TaskHistory]:
        stmt = (
            select(TaskHistory)
            .where(TaskHistory.task_id == task_id)
            .order_by(TaskHistory.created_at.asc())
        )
        return list(self.db.scalars(stmt).all())
