from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    ForeignKey,
    Integer,
    JSON,
    String,
)
from sqlalchemy.sql import func

from app.db.database import Base


class WildlifeAnalysis(Base):
    __tablename__ = "wildlife_analyses"

    id = Column(Integer, primary_key=True, index=True)

    evidence_id = Column(
        Integer,
        ForeignKey("evidence.id"),
        nullable=False,
        index=True,
    )

    wildlife_detected = Column(Boolean, nullable=False)

    total_detections = Column(Integer, nullable=False)

    detections = Column(JSON, nullable=False)

    model_name = Column(String(100), nullable=False)

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )