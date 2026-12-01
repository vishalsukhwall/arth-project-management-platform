import logging
from typing import Any, Callable, Dict, Optional
from sqlalchemy.orm import Session

from app.authorization.project_policies import (
    PROJECT_DELETE,
    PROJECT_MANAGE_MEMBERS,
    PROJECT_UPDATE,
    PROJECT_VIEW,
    evaluate_project_delete,
    evaluate_project_manage_members,
    evaluate_project_update,
    evaluate_project_view,
)
from app.authorization.task_policies import (
    TASK_COMPLETE,
    TASK_CREATE,
    TASK_DELETE,
    TASK_UPDATE,
    evaluate_task_complete,
    evaluate_task_create,
    evaluate_task_delete,
    evaluate_task_update,
)
from app.core.exceptions import AppException, NotFoundException
from app.models.user import User

logger = logging.getLogger(__name__)

PolicyEvaluator = Callable[[User, Any, Session, Dict[str, Any]], None]

POLICY_REGISTRY: Dict[str, PolicyEvaluator] = {
    PROJECT_VIEW: evaluate_project_view,
    PROJECT_UPDATE: evaluate_project_update,
    PROJECT_DELETE: evaluate_project_delete,
    PROJECT_MANAGE_MEMBERS: evaluate_project_manage_members,
    TASK_CREATE: evaluate_task_create,
    TASK_UPDATE: evaluate_task_update,
    TASK_DELETE: evaluate_task_delete,
    TASK_COMPLETE: evaluate_task_complete,
}


def authorize(
    user: User,
    action: str,
    resource: Any,
    db: Session,
    context: Optional[Dict[str, Any]] = None,
) -> None:
    """
    Centralized Policy-Based Access Control (PBAC) decision point.

    Evaluates the registered policy for `action` against `user`, `resource`,
    and optional `context`. Raises NotFoundException if `resource` is None,
    or AuthorizationError / PolicyValidationError when denied.
    """
    if resource is None:
        raise NotFoundException("Requested resource was not found")

    evaluator = POLICY_REGISTRY.get(action)
    if evaluator is None:
        raise ValueError(f"Unknown authorization action: {action}")

    eval_context = context or {}
    resource_type = type(resource).__name__
    resource_id = getattr(resource, "id", None)

    try:
        evaluator(user, resource, db, eval_context)
        logger.info(
            "PBAC ALLOW | user_id=%s action=%s resource=%s:%s",
            user.id,
            action,
            resource_type,
            resource_id,
        )
    except AppException as exc:
        logger.warning(
            "PBAC DENY | user_id=%s action=%s resource=%s:%s reason=%s",
            user.id,
            action,
            resource_type,
            resource_id,
            exc.message,
        )
        raise
