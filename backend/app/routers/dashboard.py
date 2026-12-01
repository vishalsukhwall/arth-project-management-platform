from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.core.security import get_current_user
from app.database.connection import get_db
from app.models.user import User
from app.schemas import APIResponse
from app.schemas.dashboard import DashboardStatsResponse
from app.services import dashboard_service

router = APIRouter(prefix="/api/dashboard", tags=["Dashboard"])


@router.get(
    "/stats",
    response_model=APIResponse[DashboardStatsResponse],
    status_code=status.HTTP_200_OK,
)
def get_dashboard_stats(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> APIResponse[DashboardStatsResponse]:
    """Retrieve KPI summary statistics strictly across accessible projects."""
    stats = dashboard_service.get_dashboard_stats(db, current_user)
    return APIResponse(
        success=True,
        message="Dashboard statistics retrieved successfully",
        data=stats,
    )
