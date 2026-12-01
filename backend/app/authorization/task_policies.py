from typing import Any, Dict
from sqlalchemy.orm import Session

from app.authorization.authorization_errors import (
    AuthorizationError,
    PolicyValidationError,
)
from app.authorization.project_policies import is_project_member
from app.models.project import Project
from app.models.task import Task, TaskStatus
from app.models.user import User

TASK_CREATE = "task:create"
TASK_UPDATE = "task:update"
TASK_DELETE = "task:delete"
TASK_COMPLETE = "task:complete"


def evaluate_task_create(
    user: User, project: Project, db: Session, context: Dict[str, Any]
) -> None:
    """Policy 4: Only members of the target project can create tasks inside it."""
    if not is_project_member(db, project.id, user.id):
        raise AuthorizationError(
            "Access denied: only project members can create tasks in this project"
        )


def evaluate_task_update(
    user: User, task: Task, db: Session, context: Dict[str, Any]
) -> None:
    """Policy 5: Only the task creator or current assignee can update the task."""
    if task.created_by != user.id and task.assignee_id != user.id:
        raise AuthorizationError(
            "Access denied: only the task creator or assignee can update this task"
        )


def evaluate_task_delete(
    user: User, task: Task, db: Session, context: Dict[str, Any]
) -> None:
    """
    Policy 6: A task can ONLY be deleted if BOTH conditions are true:
      1. task.status == 'Todo'
      2. requesting user is the project owner (project.owner_id == user.id)
    """
    project = task.project or db.query(Project).filter(Project.id == task.project_id).first()
    if project is None or project.owner_id != user.id:
        raise AuthorizationError(
            "Access denied: only the project owner can delete tasks"
        )

    if task.status != TaskStatus.TODO.value:
        raise AuthorizationError(
            "Access denied: only tasks in 'Todo' status can be deleted"
        )


def evaluate_task_complete(
    user: User, task: Task, db: Session, context: Dict[str, Any]
) -> None:
    """
    Policy 7: A task can ONLY transition to status='Completed' if BOTH conditions are true:
      1. assignee_id is NOT NULL (has an assigned user)
      2. title is non-empty AND description is non-empty/meaningful
    """
    effective_assignee_id = context.get("assignee_id", task.assignee_id)
    effective_title = context.get("title", task.title)
    effective_description = context.get("description", task.description)

    missing = []
    if effective_assignee_id is None:
        missing.append("an assigned project member (assignee)")
    if not effective_title or not str(effective_title).strip():
        missing.append("a non-empty title")
    if not effective_description or not str(effective_description).strip():
        missing.append("a non-empty description")

    if missing:
        raise PolicyValidationError(
            f"Cannot mark task as Completed: task must have {', '.join(missing)}"
        )
