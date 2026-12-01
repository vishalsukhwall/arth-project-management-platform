from typing import Optional
from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.core.security import get_current_user
from app.database.connection import get_db
from app.models.task import TaskPriority, TaskStatus
from app.models.user import User
from app.schemas import APIResponse
from app.schemas.task import (
    PaginatedTaskResponse,
    TaskCreateRequest,
    TaskResponse,
    TaskUpdateRequest,
)
from app.services import task_service

router = APIRouter(prefix="/api", tags=["Tasks"])


@router.post(
    "/projects/{project_id}/tasks",
    response_model=APIResponse[TaskResponse],
    status_code=status.HTTP_201_CREATED,
)
def create_task(
    project_id: int,
    payload: TaskCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> APIResponse[TaskResponse]:
    """Create a task inside a project (PBAC: task:create)."""
    task = task_service.create_task(db, current_user, project_id, payload)
    return APIResponse(
        success=True,
        message="Task created successfully",
        data=task,
    )


@router.get(
    "/projects/{project_id}/tasks",
    response_model=APIResponse[PaginatedTaskResponse],
    status_code=status.HTTP_200_OK,
)
def list_project_tasks(
    project_id: int,
    search: Optional[str] = Query(default=None),
    status_filter: Optional[TaskStatus] = Query(default=None, alias="status"),
    priority: Optional[TaskPriority] = Query(default=None),
    page: int = Query(default=1, ge=1),
    limit: int = Query(default=10, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> APIResponse[PaginatedTaskResponse]:
    """List tasks within a project with search, filters, and pagination (PBAC: project:view)."""
    result = task_service.list_project_tasks(
        db=db,
        current_user=current_user,
        project_id=project_id,
        search=search,
        status=status_filter,
        priority=priority,
        page=page,
        limit=limit,
    )
    return APIResponse(
        success=True,
        message="Project tasks retrieved successfully",
        data=result,
    )


@router.get(
    "/tasks",
    response_model=APIResponse[PaginatedTaskResponse],
    status_code=status.HTTP_200_OK,
)
def list_global_tasks(
    search: Optional[str] = Query(default=None),
    status_filter: Optional[TaskStatus] = Query(default=None, alias="status"),
    priority: Optional[TaskPriority] = Query(default=None),
    project_id: Optional[int] = Query(default=None, gt=0),
    assigned_to_me: Optional[bool] = Query(default=None),
    page: int = Query(default=1, ge=1),
    limit: int = Query(default=10, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> APIResponse[PaginatedTaskResponse]:
    """Search and filter tasks across all projects the user belongs to."""
    result = task_service.list_global_tasks(
        db=db,
        current_user=current_user,
        search=search,
        status=status_filter,
        priority=priority,
        project_id=project_id,
        assigned_to_me=assigned_to_me,
        page=page,
        limit=limit,
    )
    return APIResponse(
        success=True,
        message="Tasks retrieved successfully",
        data=result,
    )


@router.get(
    "/tasks/{task_id}",
    response_model=APIResponse[TaskResponse],
    status_code=status.HTTP_200_OK,
)
def get_task(
    task_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> APIResponse[TaskResponse]:
    """Retrieve a task by ID (PBAC: project:view on parent project)."""
    task = task_service.get_task(db, current_user, task_id)
    return APIResponse(
        success=True,
        message="Task retrieved successfully",
        data=task,
    )


@router.put(
    "/tasks/{task_id}",
    response_model=APIResponse[TaskResponse],
    status_code=status.HTTP_200_OK,
)
def put_task(
    task_id: int,
    payload: TaskUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> APIResponse[TaskResponse]:
    """Update a task (PBAC: task:update, and task:complete if transitioning to Completed)."""
    task = task_service.update_task(db, current_user, task_id, payload)
    return APIResponse(
        success=True,
        message="Task updated successfully",
        data=task,
    )


@router.patch(
    "/tasks/{task_id}",
    response_model=APIResponse[TaskResponse],
    status_code=status.HTTP_200_OK,
)
def patch_task(
    task_id: int,
    payload: TaskUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> APIResponse[TaskResponse]:
    """Partially update a task (PBAC: task:update, and task:complete if transitioning to Completed)."""
    task = task_service.update_task(db, current_user, task_id, payload)
    return APIResponse(
        success=True,
        message="Task updated successfully",
        data=task,
    )


@router.delete(
    "/tasks/{task_id}",
    response_model=APIResponse[None],
    status_code=status.HTTP_200_OK,
)
def delete_task(
    task_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> APIResponse[None]:
    """Delete a task (PBAC: task:delete - owner only and status must be Todo)."""
    task_service.delete_task(db, current_user, task_id)
    return APIResponse(
        success=True,
        message="Task deleted successfully",
        data=None,
    )
