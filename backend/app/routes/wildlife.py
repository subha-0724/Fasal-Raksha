
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.schemas.wildlife import WildlifeAnalysisResponse
from app.core.deps import get_db, get_current_user
from app.config import get_settings
from app.models.user import User, UserRole
from app.models.incident import DamageType
from app.models.evidence import Evidence
from app.services.incident_service import get_incident_by_id_for_officer
from app.ai.wildlife_detector import analyze_wildlife_image
from app.schemas.wildlife import (
    WildlifeAnalysisResponse,
    WildlifeAnalysisHistoryResponse,
)
from app.models.wildlife_analysis import WildlifeAnalysis

router = APIRouter(
    prefix="/incidents",
    tags=["Wildlife AI"],
)

settings = get_settings()

UPLOAD_DIR = Path(settings.UPLOAD_DIR).resolve()


@router.post(
    "/{incident_id}/evidence/{evidence_id}/analyze",
    response_model=WildlifeAnalysisResponse,
)
def analyze_evidence(
    incident_id: int,
    evidence_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    # Only forest officers and admins can analyze wildlife evidence.
    allowed_roles = {
        UserRole.FOREST_OFFICER,
        UserRole.ADMIN,
    }

    if current_user.role not in allowed_roles:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only forest officers and admins can analyze wildlife evidence",
        )

    # Verify incident access using existing officer permissions.
    incident = get_incident_by_id_for_officer(
        db=db,
        incident_id=incident_id,
        current_user=current_user,
    )

    if incident is None or incident.damage_type != DamageType.ANIMAL:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Animal incident not found or access denied",
        )

    # Retrieve evidence belonging to this incident.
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

    # Only supported image formats can be analyzed.
    allowed_image_types = {
        "image/jpeg",
        "image/png",
        "image/webp",
    }

    if evidence.file_type not in allowed_image_types:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Wildlife analysis supports JPEG, PNG and WEBP images only",
        )

    # Validate file path and prevent directory traversal.
    file_path = Path(evidence.file_path).resolve()

    if (
        UPLOAD_DIR not in file_path.parents
        or file_path.is_symlink()
        or not file_path.is_file()
    ):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Evidence image not found or invalid",
        )

    # Run wildlife detection.
    try:
        result = analyze_wildlife_image(str(file_path))

    except FileNotFoundError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Evidence image file not found",
        )

    except Exception:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Wildlife analysis failed",
        )

        # Save the AI analysis result to the database.
    try:
        analysis = WildlifeAnalysis(
            evidence_id=evidence.id,
            wildlife_detected=result["wildlife_detected"],
            total_detections=result["total_detections"],
            detections=result["detections"],
            model_name="YOLOv8n (COCO pretrained)",
        )

        db.add(analysis)
        db.commit()
        db.refresh(analysis)

    except Exception:
        db.rollback()

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to save wildlife analysis",
        )

    # Save the AI analysis result to the database.
    try:
        analysis = WildlifeAnalysis(
            evidence_id=evidence.id,
            wildlife_detected=result["wildlife_detected"],
            total_detections=result["total_detections"],
            detections=result["detections"],
            model_name="YOLOv8n (COCO pretrained)",
        )

        db.add(analysis)
        db.commit()
        db.refresh(analysis)

    except Exception:
        db.rollback()

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to save wildlife analysis",
        )

    return {
        "evidence_id": evidence.id,
        "incident_id": incident.id,
        **result,
        "model_name": "YOLOv8n (COCO pretrained)",
        "advisory": (
            "AI detection is supporting evidence only. "
            "It does not establish the cause of crop damage "
            "or determine insurance eligibility. "
            "Human officer verification is required."
        ),
    }
@router.get(
    "/{incident_id}/evidence/{evidence_id}/analyses",
    response_model=list[WildlifeAnalysisHistoryResponse],
)
def get_wildlife_analysis_history(
    incident_id: int,
    evidence_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    # Only forest officers and admins can view analysis history.
    allowed_roles = {
        UserRole.FOREST_OFFICER,
        UserRole.ADMIN,
    }

    if current_user.role not in allowed_roles:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only forest officers and admins can view wildlife analysis history",
        )

    # Verify access to the animal incident.
    incident = get_incident_by_id_for_officer(
        db=db,
        incident_id=incident_id,
        current_user=current_user,
    )

    if incident is None or incident.damage_type != DamageType.ANIMAL:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Animal incident not found or access denied",
        )

    # Verify that the evidence belongs to this incident.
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

    # Retrieve saved analyses, newest first.
    analyses = (
        db.query(WildlifeAnalysis)
        .filter(WildlifeAnalysis.evidence_id == evidence_id)
        .order_by(
            WildlifeAnalysis.created_at.desc(),
            WildlifeAnalysis.id.desc(),
        )
        .all()
    )

    return analyses
