from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.models.task import TaskPriority, TaskStatus
from app.schemas.project import UserSummary


class TaskCreateRequest(BaseModel):
    """Payload for creating a task within a project."""

    title: str = Field(..., min_length=1, max_length=200)
    description: Optional[str] = Field(default=None, max_length=10000)
    assignee_id: Optional[int] = Field(default=None, gt=0)
    priority: TaskPriority = TaskPriority.MEDIUM
    due_date: Optional[datetime] = None

    @field_validator("title")
    @classmethod
    def validate_title(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Task title cannot be empty")
        return cleaned


class TaskUpdateRequest(BaseModel):
    """Payload for updating task fields or transitioning task status."""

    title: Optional[str] = Field(default=None, min_length=1, max_length=200)
    description: Optional[str] = Field(default=None, max_length=10000)
    assignee_id: Optional[int] = Field(default=None, gt=0)
    priority: Optional[TaskPriority] = None
    status: Optional[TaskStatus] = None
    due_date: Optional[datetime] = None

    @field_validator("title")
    @classmethod
    def validate_title(cls, value: Optional[str]) -> Optional[str]:
        if value is None:
            return None
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Task title cannot be empty")
        return cleaned


class TaskResponse(BaseModel):
    """Detailed task representation."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    project_id: int
    project_name: str
    project_owner_id: int
    title: str
    description: Optional[str] = None
    created_by: int
    creator: UserSummary
    assignee_id: Optional[int] = None
    assignee: Optional[UserSummary] = None
    priority: TaskPriority
    status: TaskStatus
    due_date: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime


class PaginatedTaskResponse(BaseModel):
    """Paginated list of tasks."""

    items: List[TaskResponse]
    page: int
    limit: int
    total: int
    total_pages: int
