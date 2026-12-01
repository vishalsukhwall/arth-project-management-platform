from typing import List
from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.core.security import get_current_user
from app.database.connection import get_db
from app.models.user import User
from app.schemas import APIResponse
from app.schemas.project import (
    ProjectCreateRequest,
    ProjectMemberAddRequest,
    ProjectMemberResponse,
    ProjectResponse,
    ProjectUpdateRequest,
)
from app.services import project_service

router = APIRouter(prefix="/api/projects", tags=["Projects & Members"])


@router.post(
    "",
    response_model=APIResponse[ProjectResponse],
    status_code=status.HTTP_201_CREATED,
)
def create_project(
    payload: ProjectCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> APIResponse[ProjectResponse]:
    """Create a new project and automatically add the creator as a member."""
    project = project_service.create_project(db, current_user, payload)
    return APIResponse(
        success=True,
        message="Project created successfully",
        data=project,
    )


@router.get(
    "",
    response_model=APIResponse[List[ProjectResponse]],
    status_code=status.HTTP_200_OK,
)
def list_projects(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> APIResponse[List[ProjectResponse]]:
    """List all projects accessible to the authenticated user."""
    projects = project_service.list_accessible_projects(db, current_user)
    return APIResponse(
        success=True,
        message="Projects retrieved successfully",
        data=projects,
    )


@router.get(
    "/{project_id}",
    response_model=APIResponse[ProjectResponse],
    status_code=status.HTTP_200_OK,
)
def get_project(
    project_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> APIResponse[ProjectResponse]:
    """Get project details (PBAC: project:view)."""
    project = project_service.get_project(db, current_user, project_id)
    return APIResponse(
        success=True,
        message="Project retrieved successfully",
        data=project,
    )


@router.put(
    "/{project_id}",
    response_model=APIResponse[ProjectResponse],
    status_code=status.HTTP_200_OK,
)
def update_project(
    project_id: int,
    payload: ProjectUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> APIResponse[ProjectResponse]:
    """Update project details (PBAC: project:update)."""
    project = project_service.update_project(db, current_user, project_id, payload)
    return APIResponse(
        success=True,
        message="Project updated successfully",
        data=project,
    )


@router.delete(
    "/{project_id}",
    response_model=APIResponse[None],
    status_code=status.HTTP_200_OK,
)
def delete_project(
    project_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> APIResponse[None]:
    """Delete a project and cascade delete its members and tasks (PBAC: project:delete)."""
    project_service.delete_project(db, current_user, project_id)
    return APIResponse(
        success=True,
        message="Project deleted successfully",
        data=None,
    )


@router.post(
    "/{project_id}/members",
    response_model=APIResponse[ProjectMemberResponse],
    status_code=status.HTTP_201_CREATED,
)
def add_member(
    project_id: int,
    payload: ProjectMemberAddRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> APIResponse[ProjectMemberResponse]:
    """Add a registered user to a project (PBAC: project:manage_members)."""
    member = project_service.add_project_member(db, current_user, project_id, payload)
    return APIResponse(
        success=True,
        message="Member added to project successfully",
        data=member,
    )


@router.get(
    "/{project_id}/members",
    response_model=APIResponse[List[ProjectMemberResponse]],
    status_code=status.HTTP_200_OK,
)
def list_members(
    project_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> APIResponse[List[ProjectMemberResponse]]:
    """List members of a project (PBAC: project:view)."""
    members = project_service.list_project_members(db, current_user, project_id)
    return APIResponse(
        success=True,
        message="Project members retrieved successfully",
        data=members,
    )


@router.delete(
    "/{project_id}/members/{user_id}",
    response_model=APIResponse[None],
    status_code=status.HTTP_200_OK,
)
def remove_member(
    project_id: int,
    user_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> APIResponse[None]:
    """Remove a member from a project and unassign their tasks (PBAC: project:manage_members)."""
    project_service.remove_project_member(db, current_user, project_id, user_id)
    return APIResponse(
        success=True,
        message="Member removed from project successfully",
        data=None,
    )
