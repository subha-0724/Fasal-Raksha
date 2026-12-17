
import os
import uuid
from pathlib import Path

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.core.deps import get_db, get_current_user
from app.config import get_settings
from app.models.user import User, UserRole
from app.models.incident import Incident
from app.models.evidence import Evidence
from app.schemas.evidence import EvidenceResponse
from app.services.evidence_service import get_incident_evidence
from app.services.incident_service import get_incident_by_id_for_officer


router = APIRouter(
    prefix="/incidents",
    tags=["Evidence"],
)

settings = get_settings()
UPLOAD_DIR = Path(settings.UPLOAD_DIR).resolve()

os.makedirs(UPLOAD_DIR, exist_ok=True)


def get_authorized_incident(
    db: Session,
    incident_id: int,
    current_user: User,
):
    incident = (
        db.query(Incident)
        .filter(Incident.id == incident_id)
        .first()
    )

    if incident is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Incident not found",
        )

    if current_user.role == UserRole.FARMER:
        if incident.farmer_id != current_user.id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You can only access your own incident evidence",
            )
        return incident

    if current_user.role in {
        UserRole.FOREST_OFFICER,
        UserRole.AGRICULTURE_OFFICER,
        UserRole.ADMIN,
    }:
        authorized_incident = get_incident_by_id_for_officer(
            db=db,
            incident_id=incident_id,
            current_user=current_user,
        )

        if authorized_incident is None:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You are not authorized to access this incident",
            )

        return authorized_incident

    raise HTTPException(
        status_code=status.HTTP_403_FORBIDDEN,
        detail="You are not authorized to access evidence",
    )


@router.post(
    "/{incident_id}/evidence",
    response_model=EvidenceResponse,
    status_code=status.HTTP_201_CREATED,
)
def upload_evidence(
    incident_id: int,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if current_user.role != UserRole.FARMER:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only farmers can upload evidence",
        )

    incident = (
        db.query(Incident)
        .filter(
            Incident.id == incident_id,
            Incident.farmer_id == current_user.id,
        )
        .first()
    )

    if incident is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Incident not found",
        )

    allowed_types = (
        settings.allowed_image_types_list
        + settings.allowed_video_types_list
    )

    if file.content_type not in allowed_types:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Unsupported file type",
        )

    max_size = settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024
    file_content = file.file.read(max_size + 1)

    if len(file_content) > max_size:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"File size exceeds {settings.MAX_UPLOAD_SIZE_MB} MB",
        )

    signatures_valid = {
        "image/jpeg": file_content.startswith(b"\xff\xd8\xff"),
        "image/png": file_content.startswith(b"\x89PNG\r\n\x1a\n"),
        "image/webp": (
            len(file_content) >= 12
            and file_content[:4] == b"RIFF"
            and file_content[8:12] == b"WEBP"
        ),
        "video/mp4": (
            len(file_content) >= 12
            and file_content[4:8] == b"ftyp"
        ),
        "video/webm": file_content.startswith(b"\x1a\x45\xdf\xa3"),
    }

    if not signatures_valid.get(file.content_type, False):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="File content does not match its declared type",
        )

    extension_map = {
        "image/jpeg": ".jpg",
        "image/png": ".png",
        "image/webp": ".webp",
        "video/mp4": ".mp4",
        "video/webm": ".webm",
    }

    file_extension = extension_map[file.content_type]
    unique_filename = f"{uuid.uuid4().hex}{file_extension}"

    file_path = UPLOAD_DIR / unique_filename

    try:
        with open(file_path, "wb") as buffer:
            buffer.write(file_content)

        evidence = Evidence(
            incident_id=incident.id,
            file_name=file.filename or unique_filename,
            file_path=str(file_path),
            file_type=file.content_type,
        )

        db.add(evidence)
        db.commit()
        db.refresh(evidence)

    except Exception:
        db.rollback()

        if file_path.exists():
            file_path.unlink()

        raise

    return evidence


@router.get(
    "/{incident_id}/evidence",
    response_model=list[EvidenceResponse],
)
def list_incident_evidence(
    incident_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    get_authorized_incident(
        db=db,
        incident_id=incident_id,
        current_user=current_user,
    )

    return get_incident_evidence(
        db=db,
        incident_id=incident_id,
    )


@router.get(
    "/{incident_id}/evidence/{evidence_id}/file",
)
def download_evidence_file(
    incident_id: int,
    evidence_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    get_authorized_incident(
        db=db,
        incident_id=incident_id,
        current_user=current_user,
    )

    evidence = (
        db.query(Evidence)
        .filter(
            Evidence.id == evidence_id,
            Evidence.incident_id == incident_id,
        )
        .first()
    )

    if evidence is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Evidence not found",
        )

    original_path = Path(evidence.file_path)

    if original_path.is_symlink():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid evidence file path",
        )

    file_path = original_path.resolve()

    if UPLOAD_DIR not in file_path.parents:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid evidence file path",
        )

    if not file_path.is_file():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Evidence file not found",
        )

    return FileResponse(
        path=str(file_path),
        media_type=evidence.file_type,
        filename=evidence.file_name,
    )
