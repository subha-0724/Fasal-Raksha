
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.deps import get_db, get_current_user
from app.models.user import User
from app.schemas.incident import (
    IncidentCreate,
    IncidentResponse,
    IncidentStatusUpdate,
)
from app.services.incident_service import (
    create_incident,
    get_farmer_incidents,
    get_incident_by_id,
    get_officer_incidents,
    update_incident_status,
    get_incident_by_id_for_officer,
)
from app.models.user import User, UserRole
router = APIRouter(
    prefix="/incidents",
    tags=["Incidents"],
)


@router.post(
    "/",
    response_model=IncidentResponse,
    status_code=status.HTTP_201_CREATED,
)
def report_incident(
    incident_data: IncidentCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if current_user.role.value != "farmer":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only farmers can report incidents",
        )

    return create_incident(
        db=db,
        incident_data=incident_data,
        current_user=current_user,
    )


@router.get(
    "/",
    response_model=list[IncidentResponse],
)
def list_my_incidents(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if current_user.role.value != "farmer":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only farmers can view their own incidents",
        )

    return get_farmer_incidents(
        db=db,
        current_user=current_user,
    )
@router.get(
    "/{incident_id}",
    response_model=IncidentResponse,
)
def get_my_incident(
    incident_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if current_user.role.value != "farmer":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only farmers can view their own incidents",
        )

    incident = get_incident_by_id(
        db=db,
        incident_id=incident_id,
        current_user=current_user,
    )

    if incident is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Incident not found",
        )

    return incident
@router.get(
    "/officer/assigned",
    response_model=list[IncidentResponse],
)
def list_officer_incidents(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    allowed_roles = {
        UserRole.AGRICULTURE_OFFICER,
        UserRole.FOREST_OFFICER,
        UserRole.ADMIN,
    }

    if current_user.role not in allowed_roles:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only officers and admins can view assigned incidents",
        )

    return get_officer_incidents(
        db=db,
        current_user=current_user,
    )
@router.patch(
    "/{incident_id}/status",
    response_model=IncidentResponse,
)
def change_incident_status(
    incident_id: int,
    status_data: IncidentStatusUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    allowed_roles = {
        UserRole.AGRICULTURE_OFFICER,
        UserRole.FOREST_OFFICER,
        UserRole.ADMIN,
    }

    if current_user.role not in allowed_roles:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only officers and admins can update incident status",
        )

    incident = get_incident_by_id_for_officer(
        db=db,
        incident_id=incident_id,
        current_user=current_user,
    )

    if incident is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Incident not found or access denied",
        )

    try:
        updated_incident = update_incident_status(
            db=db,
            incident_id=incident_id,
            new_status=status_data.status,
        )
    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(error),
        )

    return updated_incident