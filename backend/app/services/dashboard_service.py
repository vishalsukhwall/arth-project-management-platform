from sqlalchemy import func
from sqlalchemy.orm import Session, joinedload

from app.models.project import Project
from app.models.project_member import ProjectMember
from app.models.task import Task, TaskStatus
from app.models.user import User
from app.schemas.dashboard import DashboardStatsResponse
from app.services.project_service import build_project_response, get_project_counts_map
from app.services.task_service import build_task_response


def get_dashboard_stats(db: Session, current_user: User) -> DashboardStatsResponse:
    """Compute KPI stats and recent items strictly across accessible projects."""
    accessible_project_ids_q = db.query(ProjectMember.project_id).filter(
        ProjectMember.user_id == current_user.id
    )
    accessible_project_ids = [row[0] for row in accessible_project_ids_q.all()]

    total_projects = len(accessible_project_ids)
    if total_projects == 0:
        return DashboardStatsResponse(
            total_projects=0,
            active_projects=0,
            total_tasks=0,
            completed_tasks=0,
            pending_tasks=0,
            recent_projects=[],
            recent_tasks=[],
        )

    active_projects = (
        db.query(func.count(func.distinct(Task.project_id)))
        .filter(
            Task.project_id.in_(accessible_project_ids),
            Task.status != TaskStatus.COMPLETED.value,
        )
        .scalar()
        or 0
    )

    total_tasks = (
        db.query(func.count(Task.id))
        .filter(Task.project_id.in_(accessible_project_ids))
        .scalar()
        or 0
    )

    completed_tasks = (
        db.query(func.count(Task.id))
        .filter(
            Task.project_id.in_(accessible_project_ids),
            Task.status == TaskStatus.COMPLETED.value,
        )
        .scalar()
        or 0
    )

    pending_tasks = total_tasks - completed_tasks

    recent_project_objs = (
        db.query(Project)
        .options(joinedload(Project.owner))
        .filter(Project.id.in_(accessible_project_ids))
        .order_by(Project.updated_at.desc(), Project.id.desc())
        .limit(5)
        .all()
    )
    recent_ids = [p.id for p in recent_project_objs]
    member_counts, task_counts = get_project_counts_map(db, recent_ids)
    recent_projects = [
        build_project_response(db, p, member_counts, task_counts)
        for p in recent_project_objs
    ]

    recent_task_objs = (
        db.query(Task)
        .options(
            joinedload(Task.project),
            joinedload(Task.creator),
            joinedload(Task.assignee),
        )
        .filter(Task.project_id.in_(accessible_project_ids))
        .order_by(Task.updated_at.desc(), Task.id.desc())
        .limit(5)
        .all()
    )
    recent_tasks = [build_task_response(t) for t in recent_task_objs]

    return DashboardStatsResponse(
        total_projects=total_projects,
        active_projects=active_projects,
        total_tasks=total_tasks,
        completed_tasks=completed_tasks,
        pending_tasks=pending_tasks,
        recent_projects=recent_projects,
        recent_tasks=recent_tasks,
    )
