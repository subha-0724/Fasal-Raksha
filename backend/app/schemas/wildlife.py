from datetime import datetime

from pydantic import BaseModel, ConfigDict


class BoundingBoxResponse(BaseModel):
    x1: float
    y1: float
    x2: float
    y2: float


class WildlifeDetectionResponse(BaseModel):
    label: str
    confidence: float
    bounding_box: BoundingBoxResponse


class WildlifeAnalysisResponse(BaseModel):
    model_config = ConfigDict(protected_namespaces=())

    evidence_id: int
    incident_id: int
    image: str
    wildlife_detected: bool
    total_detections: int
    detections: list[WildlifeDetectionResponse]
    model_name: str
    advisory: str


class WildlifeAnalysisHistoryResponse(BaseModel):
    model_config = ConfigDict(
        from_attributes=True,
        protected_namespaces=(),
    )

    id: int
    evidence_id: int
    wildlife_detected: bool
    total_detections: int
    detections: list[WildlifeDetectionResponse]
    model_name: str
    created_at: datetime