from typing import Any, Dict
from sqlalchemy.orm import Session

from app.authorization.authorization_errors import AuthorizationError
from app.models.project import Project
from app.models.project_member import ProjectMember
from app.models.user import User

PROJECT_VIEW = "project:view"
PROJECT_UPDATE = "project:update"
PROJECT_DELETE = "project:delete"
PROJECT_MANAGE_MEMBERS = "project:manage_members"


def is_project_member(db: Session, project_id: int, user_id: int) -> bool:
    """Return True if the user has a ProjectMember record for the project."""
    return (
        db.query(ProjectMember.id)
        .filter(
            ProjectMember.project_id == project_id,
            ProjectMember.user_id == user_id,
        )
        .first()
        is not None
    )


def evaluate_project_view(
    user: User, project: Project, db: Session, context: Dict[str, Any]
) -> None:
    """Policy 1: Only project members can view the project or its tasks."""
    if not is_project_member(db, project.id, user.id):
        raise AuthorizationError(
            "Access denied: you must be a member of this project to view it"
        )


def evaluate_project_update(
    user: User, project: Project, db: Session, context: Dict[str, Any]
) -> None:
    """Policy 2: Only the project's owner_id can update project details."""
    if project.owner_id != user.id:
        raise AuthorizationError(
            "Access denied: only the project owner can update this project"
        )


def evaluate_project_delete(
    user: User, project: Project, db: Session, context: Dict[str, Any]
) -> None:
    """Policy 3: Only the project's owner_id can delete the project."""
    if project.owner_id != user.id:
        raise AuthorizationError(
            "Access denied: only the project owner can delete this project"
        )


def evaluate_project_manage_members(
    user: User, project: Project, db: Session, context: Dict[str, Any]
) -> None:
    """Only the project owner can add or remove project members."""
    if project.owner_id != user.id:
        raise AuthorizationError(
            "Access denied: only the project owner can manage project members"
        )
