from sqlalchemy.orm import Session

from app.models.evidence import Evidence


def get_incident_evidence(
    db: Session,
    incident_id: int,
) -> list[Evidence]:
    return (
        db.query(Evidence)
        .filter(Evidence.incident_id == incident_id)
        .order_by(Evidence.uploaded_at.desc())
        .all()
    )