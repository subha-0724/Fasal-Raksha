from datetime import datetime

from pydantic import BaseModel, ConfigDict, computed_field


class EvidenceResponse(BaseModel):
    id: int
    incident_id: int
    file_name: str
    file_type: str
    uploaded_at: datetime

    model_config = ConfigDict(from_attributes=True)

    @computed_field
    @property
    def download_url(self) -> str:
        return (
            f"/api/incidents/{self.incident_id}"
            f"/evidence/{self.id}/file"
        )