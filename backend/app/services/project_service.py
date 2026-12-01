import logging
from typing import Dict, List
from sqlalchemy import func
from sqlalchemy.orm import Session, joinedload

from app.authorization.policy_engine import authorize
from app.authorization.project_policies import (
    PROJECT_DELETE,
    PROJECT_MANAGE_MEMBERS,
    PROJECT_UPDATE,
    PROJECT_VIEW,
)
from app.core.exceptions import BadRequestException, ConflictException, NotFoundException
from app.models.project import Project
from app.models.project_member import ProjectMember
from app.models.task import Task
from app.models.user import User
from app.schemas.project import (
    ProjectCreateRequest,
    ProjectMemberAddRequest,
    ProjectMemberResponse,
    ProjectResponse,
    ProjectUpdateRequest,
    UserSummary,
)

logger = logging.getLogger(__name__)


def _get_project_or_404(db: Session, project_id: int) -> Project:
    project = (
        db.query(Project)
        .options(joinedload(Project.owner))
        .filter(Project.id == project_id)
        .first()
    )
    if project is None:
        raise NotFoundException(f"Project {project_id} not found")
    return project


def build_project_response(
    db: Session,
    project: Project,
    member_counts: Dict[int, int] | None = None,
    task_counts: Dict[int, int] | None = None,
) -> ProjectResponse:
    """Serialize a Project ORM object into ProjectResponse with counts."""
    if member_counts is not None:
        m_count = member_counts.get(project.id, 0)
    else:
        m_count = (
            db.query(func.count(ProjectMember.id))
            .filter(ProjectMember.project_id == project.id)
            .scalar()
            or 0
        )

    if task_counts is not None:
        t_count = task_counts.get(project.id, 0)
    else:
        t_count = (
            db.query(func.count(Task.id))
            .filter(Task.project_id == project.id)
            .scalar()
            or 0
        )

    return ProjectResponse(
        id=project.id,
        name=project.name,
        description=project.description,
        owner_id=project.owner_id,
        owner=UserSummary.model_validate(project.owner),
        member_count=m_count,
        task_count=t_count,
        created_at=project.created_at,
        updated_at=project.updated_at,
    )


def get_project_counts_map(
    db: Session, project_ids: List[int]
) -> tuple[Dict[int, int], Dict[int, int]]:
    """Fetch member_count and task_count in bulk for a list of project IDs."""
    if not project_ids:
        return {}, {}

    member_rows = (
        db.query(ProjectMember.project_id, func.count(ProjectMember.id))
        .filter(ProjectMember.project_id.in_(project_ids))
        .group_by(ProjectMember.project_id)
        .all()
    )
    task_rows = (
        db.query(Task.project_id, func.count(Task.id))
        .filter(Task.project_id.in_(project_ids))
        .group_by(Task.project_id)
        .all()
    )
    return dict(member_rows), dict(task_rows)


def create_project(
    db: Session, current_user: User, payload: ProjectCreateRequest
) -> ProjectResponse:
    """Create a project and automatically enroll the creator as owner & member."""
    project = Project(
        name=payload.name,
        description=payload.description,
        owner_id=current_user.id,
    )
    db.add(project)
    db.flush()

    membership = ProjectMember(
        project_id=project.id,
        user_id=current_user.id,
    )
    db.add(membership)
    db.commit()
    db.refresh(project)

    project = _get_project_or_404(db, project.id)
    logger.info("Project created id=%s owner_id=%s", project.id, current_user.id)
    return build_project_response(db, project)


def list_accessible_projects(db: Session, current_user: User) -> List[ProjectResponse]:
    """Return all projects where current_user holds a ProjectMember record."""
    projects = (
        db.query(Project)
        .join(ProjectMember, ProjectMember.project_id == Project.id)
        .options(joinedload(Project.owner))
        .filter(ProjectMember.user_id == current_user.id)
        .order_by(Project.updated_at.desc(), Project.id.desc())
        .all()
    )
    project_ids = [p.id for p in projects]
    member_counts, task_counts = get_project_counts_map(db, project_ids)
    return [
        build_project_response(db, project, member_counts, task_counts)
        for project in projects
    ]


def get_project(db: Session, current_user: User, project_id: int) -> ProjectResponse:
    """Retrieve a single project if authorized by Policy 1 (project:view)."""
    project = _get_project_or_404(db, project_id)
    authorize(current_user, PROJECT_VIEW, project, db)
    return build_project_response(db, project)


def update_project(
    db: Session,
    current_user: User,
    project_id: int,
    payload: ProjectUpdateRequest,
) -> ProjectResponse:
    """Update project details if authorized by Policy 2 (project:update)."""
    project = _get_project_or_404(db, project_id)
    authorize(current_user, PROJECT_UPDATE, project, db)

    updates = payload.model_dump(exclude_unset=True)
    for field, value in updates.items():
        setattr(project, field, value)

    db.commit()
    db.refresh(project)
    project = _get_project_or_404(db, project.id)
    logger.info("Project updated id=%s by user_id=%s", project.id, current_user.id)
    return build_project_response(db, project)


def delete_project(db: Session, current_user: User, project_id: int) -> None:
    """Delete a project (and cascade memberships/tasks) if authorized by Policy 3."""
    project = _get_project_or_404(db, project_id)
    authorize(current_user, PROJECT_DELETE, project, db)

    db.delete(project)
    db.commit()
    logger.info("Project deleted id=%s by user_id=%s", project_id, current_user.id)


def list_project_members(
    db: Session, current_user: User, project_id: int
) -> List[ProjectMemberResponse]:
    """List members of a project if authorized by Policy 1 (project:view)."""
    project = _get_project_or_404(db, project_id)
    authorize(current_user, PROJECT_VIEW, project, db)

    memberships = (
        db.query(ProjectMember)
        .options(joinedload(ProjectMember.user))
        .filter(ProjectMember.project_id == project_id)
        .order_by(ProjectMember.joined_at.asc())
        .all()
    )
    return [
        ProjectMemberResponse(
            id=m.id,
            project_id=m.project_id,
            user_id=m.user_id,
            name=m.user.name,
            email=m.user.email,
            is_owner=(m.user_id == project.owner_id),
            joined_at=m.joined_at,
        )
        for m in memberships
    ]


def add_project_member(
    db: Session,
    current_user: User,
    project_id: int,
    payload: ProjectMemberAddRequest,
) -> ProjectMemberResponse:
    """Add a registered user to the project (owner-only via PBAC)."""
    project = _get_project_or_404(db, project_id)
    authorize(current_user, PROJECT_MANAGE_MEMBERS, project, db)

    target_user = None
    if payload.user_id is not None:
        target_user = db.query(User).filter(User.id == payload.user_id).first()
    elif payload.email is not None:
        target_user = db.query(User).filter(User.email == payload.email).first()

    if target_user is None:
        raise NotFoundException("Registered user not found")

    existing = (
        db.query(ProjectMember)
        .filter(
            ProjectMember.project_id == project_id,
            ProjectMember.user_id == target_user.id,
        )
        .first()
    )
    if existing is not None:
        raise ConflictException("User is already a member of this project")

    membership = ProjectMember(project_id=project_id, user_id=target_user.id)
    db.add(membership)
    db.commit()
    db.refresh(membership)

    logger.info(
        "Added user_id=%s to project_id=%s by owner_id=%s",
        target_user.id,
        project_id,
        current_user.id,
    )
    return ProjectMemberResponse(
        id=membership.id,
        project_id=membership.project_id,
        user_id=target_user.id,
        name=target_user.name,
        email=target_user.email,
        is_owner=(target_user.id == project.owner_id),
        joined_at=membership.joined_at,
    )


def remove_project_member(
    db: Session,
    current_user: User,
    project_id: int,
    user_id: int,
) -> None:
    """
    Remove a member from a project (owner-only via PBAC).
    Prevents removing the project owner and unassigns any tasks assigned to the removed user.
    """
    project = _get_project_or_404(db, project_id)
    authorize(current_user, PROJECT_MANAGE_MEMBERS, project, db)

    if user_id == project.owner_id:
        raise BadRequestException("Cannot remove the project owner from the project")

    membership = (
        db.query(ProjectMember)
        .filter(
            ProjectMember.project_id == project_id,
            ProjectMember.user_id == user_id,
        )
        .first()
    )
    if membership is None:
        raise NotFoundException("User is not a member of this project")

    # Automatically unassign all tasks in this project assigned to the removed member
    db.query(Task).filter(
        Task.project_id == project_id,
        Task.assignee_id == user_id,
    ).update({Task.assignee_id: None}, synchronize_session=False)

    db.delete(membership)
    db.commit()
    logger.info(
        "Removed user_id=%s from project_id=%s and unassigned their tasks",
        user_id,
        project_id,
    )
