from app.agents.task_agent import AgentValidationError, TaskAgent
from app.db.database import get_db
from app.models.task import TaskStatus
from app.schemas.task import TaskCreate, TaskHistoryResponse, TaskResponse, TaskUpdate
from app.services.sarvam_service import SarvamAPIError
from app.services.task_service import TaskNotFoundError, TaskService
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

router = APIRouter(prefix="/tasks", tags=["tasks"])


@router.post("", response_model=TaskResponse, status_code=status.HTTP_201_CREATED)
def create_task(
    payload: TaskCreate,
    db: Session = Depends(get_db),
) -> TaskResponse:
    service = TaskService(db)
    task = service.create_task(payload)
    return TaskResponse.model_validate(task)


@router.get("", response_model=list[TaskResponse])
def list_tasks(
    status_filter: TaskStatus | None = Query(default=None, alias="status"),
    db: Session = Depends(get_db),
) -> list[TaskResponse]:
    service = TaskService(db)
    tasks = service.list_tasks(status=status_filter)
    return [TaskResponse.model_validate(t) for t in tasks]


@router.get("/{task_id}", response_model=TaskResponse)
def get_task(
    task_id: str,
    db: Session = Depends(get_db),
) -> TaskResponse:
    service = TaskService(db)
    try:
        task = service.get_task(task_id)
    except TaskNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    return TaskResponse.model_validate(task)


@router.patch("/{task_id}", response_model=TaskResponse)
def update_task(
    task_id: str,
    payload: TaskUpdate,
    db: Session = Depends(get_db),
) -> TaskResponse:
    service = TaskService(db)
    try:
        task = service.update_task(task_id, payload)
    except TaskNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    return TaskResponse.model_validate(task)


@router.delete("/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_task(
    task_id: str,
    db: Session = Depends(get_db),
) -> None:
    service = TaskService(db)
    try:
        service.delete_task(task_id)
    except TaskNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@router.post("/prioritize", response_model=list[TaskResponse])
def prioritize_tasks(db: Session = Depends(get_db)) -> list[TaskResponse]:
    service = TaskService(db)
    tasks = service.prioritize_tasks()
    return [TaskResponse.model_validate(t) for t in tasks]


@router.post("/{task_id}/breakdown", response_model=list[TaskResponse])
def breakdown_task(task_id: str, db: Session = Depends(get_db)) -> list[TaskResponse]:
    agent = TaskAgent(db)
    try:
        subtasks = agent.breakdown_task(task_id)
    except TaskNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except (AgentValidationError, SarvamAPIError) as exc:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(exc)) from exc
    return [TaskResponse.model_validate(t) for t in subtasks]


@router.post("/{task_id}/execute", response_model=TaskResponse)
def execute_task(task_id: str, db: Session = Depends(get_db)) -> TaskResponse:
    agent = TaskAgent(db)
    try:
        task = agent.execute_task(task_id)
    except TaskNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    return TaskResponse.model_validate(task)


@router.get("/{task_id}/history", response_model=list[TaskHistoryResponse])
def get_task_history(task_id: str, db: Session = Depends(get_db)) -> list[TaskHistoryResponse]:
    service = TaskService(db)
    try:
        history = service.get_task_history(task_id)
    except TaskNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    return [TaskHistoryResponse.model_validate(h) for h in history]
