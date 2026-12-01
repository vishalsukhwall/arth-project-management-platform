from typing import List
from pydantic import BaseModel

from app.schemas.project import ProjectResponse
from app.schemas.task import TaskResponse


class DashboardStatsResponse(BaseModel):
    """Aggregated project and task metrics scoped to the authenticated user."""

    total_projects: int
    active_projects: int
    total_tasks: int
    completed_tasks: int
    pending_tasks: int
    recent_projects: List[ProjectResponse] = []
    recent_tasks: List[TaskResponse] = []
