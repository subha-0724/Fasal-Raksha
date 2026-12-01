
from sqlalchemy.orm import Session

from app.models.incident import Incident, DamageType, IncidentStatus
from app.models.user import User
from app.schemas.incident import IncidentCreate


def create_incident(
    db: Session,
    incident_data: IncidentCreate,
    current_user: User,
) -> Incident:
    incident = Incident(
        farmer_id=current_user.id,
        damage_type=incident_data.damage_type,
        description=incident_data.description,
        village=incident_data.village,
        district=incident_data.district,
        state=incident_data.state,
        latitude=incident_data.latitude,
        longitude=incident_data.longitude,
        incident_date=incident_data.incident_date,
    )

    db.add(incident)
    db.commit()
    db.refresh(incident)

    return incident

def get_farmer_incidents(
    db: Session,
    current_user: User,
) -> list[Incident]:
    return (
        db.query(Incident)
        .filter(Incident.farmer_id == current_user.id)
        .order_by(Incident.created_at.desc())
        .all()
    )

def get_incident_by_id(
    db: Session,
    incident_id: int,
    current_user: User,
) -> Incident | None:
    return (
        db.query(Incident)
        .filter(
            Incident.id == incident_id,
            Incident.farmer_id == current_user.id,
        )
        .first()
    )

def get_incident_by_id(
    db: Session,
    incident_id: int,
    current_user: User,
) -> Incident | None:
    return (
        db.query(Incident)
        .filter(
            Incident.id == incident_id,
            Incident.farmer_id == current_user.id,
        )
        .first()
    )


from app.models.incident import DamageType


def get_officer_incidents(
    db: Session,
    current_user: User,
) -> list[Incident]:
    query = db.query(Incident)

    if current_user.role.value == "forest_officer":
        query = query.filter(
            Incident.damage_type == DamageType.ANIMAL
        )

    elif current_user.role.value == "agriculture_officer":
        query = query.filter(
            Incident.damage_type != DamageType.ANIMAL
        )

    return (
        query
        .order_by(Incident.created_at.desc())
        .all()
    )


def update_incident_status(
    db: Session,
    incident_id: int,
    new_status: IncidentStatus,
) -> Incident | None:
    incident = (
        db.query(Incident)
        .filter(Incident.id == incident_id)
        .first()
    )

    if incident is None:
        return None

    allowed_transitions = {
        IncidentStatus.PENDING: {
            IncidentStatus.ACKNOWLEDGED,
        },
        IncidentStatus.ACKNOWLEDGED: {
            IncidentStatus.VERIFIED,
        },
        IncidentStatus.VERIFIED: {
            IncidentStatus.APPROVED,
            IncidentStatus.REJECTED,
        },
        IncidentStatus.APPROVED: {
            IncidentStatus.PAID,
        },
        IncidentStatus.REJECTED: set(),
        IncidentStatus.PAID: set(),
    }

    if new_status not in allowed_transitions[incident.status]:
        raise ValueError(
            f"Cannot change status from "
            f"{incident.status.value} to {new_status.value}"
        )

    incident.status = new_status

    db.commit()
    db.refresh(incident)

    return incident




def get_incident_by_id_for_officer(
    db: Session,
    incident_id: int,
    current_user: User,
) -> Incident | None:
    query = db.query(Incident).filter(
        Incident.id == incident_id
    )

    if current_user.role.value == "forest_officer":
        query = query.filter(
            Incident.damage_type == DamageType.ANIMAL
        )

    elif current_user.role.value == "agriculture_officer":
        query = query.filter(
            Incident.damage_type != DamageType.ANIMAL
        )

    return query.first()
