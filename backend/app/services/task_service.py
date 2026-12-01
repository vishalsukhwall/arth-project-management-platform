import logging
import math
from typing import Optional
from sqlalchemy import or_
from sqlalchemy.orm import Session, joinedload

from app.authorization.policy_engine import authorize
from app.authorization.project_policies import PROJECT_VIEW, is_project_member
from app.authorization.task_policies import (
    TASK_COMPLETE,
    TASK_CREATE,
    TASK_DELETE,
    TASK_UPDATE,
)
from app.core.exceptions import BadRequestException, NotFoundException
from app.models.project import Project
from app.models.project_member import ProjectMember
from app.models.task import Task, TaskPriority, TaskStatus
from app.models.user import User
from app.schemas.project import UserSummary
from app.schemas.task import (
    PaginatedTaskResponse,
    TaskCreateRequest,
    TaskResponse,
    TaskUpdateRequest,
)

logger = logging.getLogger(__name__)


def _get_task_or_404(db: Session, task_id: int) -> Task:
    task = (
        db.query(Task)
        .options(
            joinedload(Task.project),
            joinedload(Task.creator),
            joinedload(Task.assignee),
        )
        .filter(Task.id == task_id)
        .first()
    )
    if task is None:
        raise NotFoundException(f"Task {task_id} not found")
    return task


def _validate_assignee_is_project_member(
    db: Session, project_id: int, assignee_id: Optional[int]
) -> None:
    if assignee_id is None:
        return
    user_exists = db.query(User.id).filter(User.id == assignee_id).first() is not None
    if not user_exists:
        raise BadRequestException(f"Assignee user {assignee_id} does not exist")
    if not is_project_member(db, project_id, assignee_id):
        raise BadRequestException(
            "Assignee must be a member of the project"
        )


def build_task_response(task: Task) -> TaskResponse:
    """Serialize a Task ORM instance into TaskResponse."""
    return TaskResponse(
        id=task.id,
        project_id=task.project_id,
        project_name=task.project.name,
        project_owner_id=task.project.owner_id,
        title=task.title,
        description=task.description,
        created_by=task.created_by,
        creator=UserSummary.model_validate(task.creator),
        assignee_id=task.assignee_id,
        assignee=UserSummary.model_validate(task.assignee) if task.assignee else None,
        priority=TaskPriority(task.priority),
        status=TaskStatus(task.status),
        due_date=task.due_date,
        created_at=task.created_at,
        updated_at=task.updated_at,
    )


def create_task(
    db: Session,
    current_user: User,
    project_id: int,
    payload: TaskCreateRequest,
) -> TaskResponse:
    """Create a task in a project (PBAC Policy 4: project members only)."""
    project = db.query(Project).filter(Project.id == project_id).first()
    if project is None:
        raise NotFoundException(f"Project {project_id} not found")

    authorize(current_user, TASK_CREATE, project, db)
    _validate_assignee_is_project_member(db, project_id, payload.assignee_id)

    task = Task(
        project_id=project_id,
        title=payload.title,
        description=payload.description,
        created_by=current_user.id,
        assignee_id=payload.assignee_id,
        priority=payload.priority.value,
        status=TaskStatus.TODO.value,
        due_date=payload.due_date,
    )
    db.add(task)
    db.commit()
    db.refresh(task)

    task = _get_task_or_404(db, task.id)
    logger.info(
        "Task created id=%s project_id=%s created_by=%s",
        task.id,
        project_id,
        current_user.id,
    )
    return build_task_response(task)


def list_project_tasks(
    db: Session,
    current_user: User,
    project_id: int,
    search: Optional[str] = None,
    status: Optional[TaskStatus] = None,
    priority: Optional[TaskPriority] = None,
    page: int = 1,
    limit: int = 10,
) -> PaginatedTaskResponse:
    """List tasks inside a project with filters & pagination (PBAC Policy 1)."""
    project = db.query(Project).filter(Project.id == project_id).first()
    if project is None:
        raise NotFoundException(f"Project {project_id} not found")

    authorize(current_user, PROJECT_VIEW, project, db)

    query = (
        db.query(Task)
        .options(
            joinedload(Task.project),
            joinedload(Task.creator),
            joinedload(Task.assignee),
        )
        .filter(Task.project_id == project_id)
    )

    if search and search.strip():
        term = f"%{search.strip()}%"
        query = query.filter(
            or_(Task.title.ilike(term), Task.description.ilike(term))
        )
    if status is not None:
        query = query.filter(Task.status == status.value)
    if priority is not None:
        query = query.filter(Task.priority == priority.value)

    total = query.count()
    total_pages = math.ceil(total / limit) if total > 0 else 1
    offset = (page - 1) * limit

    tasks = (
        query.order_by(Task.created_at.desc(), Task.id.desc())
        .offset(offset)
        .limit(limit)
        .all()
    )

    return PaginatedTaskResponse(
        items=[build_task_response(t) for t in tasks],
        page=page,
        limit=limit,
        total=total,
        total_pages=total_pages,
    )


def list_global_tasks(
    db: Session,
    current_user: User,
    search: Optional[str] = None,
    status: Optional[TaskStatus] = None,
    priority: Optional[TaskPriority] = None,
    project_id: Optional[int] = None,
    assigned_to_me: Optional[bool] = None,
    page: int = 1,
    limit: int = 10,
) -> PaginatedTaskResponse:
    """Search and filter tasks across ONLY projects where current_user is a member."""
    member_project_ids = db.query(ProjectMember.project_id).filter(
        ProjectMember.user_id == current_user.id
    )

    query = (
        db.query(Task)
        .options(
            joinedload(Task.project),
            joinedload(Task.creator),
            joinedload(Task.assignee),
        )
        .filter(Task.project_id.in_(member_project_ids))
    )

    if project_id is not None:
        query = query.filter(Task.project_id == project_id)
    if assigned_to_me:
        query = query.filter(Task.assignee_id == current_user.id)
    if search and search.strip():
        term = f"%{search.strip()}%"
        query = query.filter(
            or_(Task.title.ilike(term), Task.description.ilike(term))
        )
    if status is not None:
        query = query.filter(Task.status == status.value)
    if priority is not None:
        query = query.filter(Task.priority == priority.value)

    total = query.count()
    total_pages = math.ceil(total / limit) if total > 0 else 1
    offset = (page - 1) * limit

    tasks = (
        query.order_by(Task.created_at.desc(), Task.id.desc())
        .offset(offset)
        .limit(limit)
        .all()
    )

    return PaginatedTaskResponse(
        items=[build_task_response(t) for t in tasks],
        page=page,
        limit=limit,
        total=total,
        total_pages=total_pages,
    )


def get_task(db: Session, current_user: User, task_id: int) -> TaskResponse:
    """Get a single task (PBAC Policy 1 on parent project)."""
    task = _get_task_or_404(db, task_id)
    authorize(current_user, PROJECT_VIEW, task.project, db)
    return build_task_response(task)


def update_task(
    db: Session,
    current_user: User,
    task_id: int,
    payload: TaskUpdateRequest,
) -> TaskResponse:
    """Update a task (PBAC Policy 5 for update, Policy 7 for completion)."""
    task = _get_task_or_404(db, task_id)
    authorize(current_user, TASK_UPDATE, task, db)

    updates = payload.model_dump(exclude_unset=True)

    if "assignee_id" in updates:
        _validate_assignee_is_project_member(db, task.project_id, updates["assignee_id"])

    proposed_status = (
        updates["status"].value
        if "status" in updates and updates["status"] is not None
        else task.status
    )
    proposed_assignee_id = updates.get("assignee_id", task.assignee_id)
    proposed_title = updates.get("title", task.title)
    proposed_description = updates.get("description", task.description)

    if proposed_status == TaskStatus.COMPLETED.value:
        authorize(
            current_user,
            TASK_COMPLETE,
            task,
            db,
            context={
                "assignee_id": proposed_assignee_id,
                "title": proposed_title,
                "description": proposed_description,
            },
        )

    for field, value in updates.items():
        if field in ("priority", "status") and value is not None:
            setattr(task, field, value.value)
        else:
            setattr(task, field, value)

    db.commit()
    db.refresh(task)
    task = _get_task_or_404(db, task.id)
    logger.info("Task updated id=%s by user_id=%s", task.id, current_user.id)
    return build_task_response(task)


def delete_task(db: Session, current_user: User, task_id: int) -> None:
    """Delete a task (PBAC Policy 6: project owner only AND status == Todo)."""
    task = _get_task_or_404(db, task_id)
    authorize(current_user, TASK_DELETE, task, db)

    db.delete(task)
    db.commit()
    logger.info("Task deleted id=%s by user_id=%s", task_id, current_user.id)
