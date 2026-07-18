import logging
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from sqlalchemy.orm import Session
from datetime import datetime
from app.database import get_db, get_mongo
from app.schemas.schemas import PesticideRecommendation
from app.ml.pesticide_model import pesticide_model
from app.services.compliance_engine import compliance_engine
from app.models.models import Recommendation, User
from app.routers.auth import get_current_user

router = APIRouter()
logger = logging.getLogger(__name__)

ALLOWED_TYPES = {"image/jpeg", "image/png", "image/webp"}
MAX_BYTES     = 10 * 1024 * 1024


@router.post("/detect", response_model=PesticideRecommendation)
async def detect_pest(
    image: UploadFile = File(...),
    db:    Session    = Depends(get_db),
    mongo             = Depends(get_mongo),
    user:  User       = Depends(get_current_user),
):
    if not pesticide_model.is_ready:
        raise HTTPException(
            status_code=503,
            detail=(
                "Pest detection model is not available. "
                f"{pesticide_model.unavailable_reason()}"
            ),
        )

    if image.content_type not in ALLOWED_TYPES:
        raise HTTPException(400, "Only JPEG, PNG, or WebP images are accepted.")

    data = await image.read()
    if len(data) > MAX_BYTES:
        raise HTTPException(400, "Image must be under 10 MB.")

    # 1. Store raw image in MongoDB when available.
    img_doc = {
        "farmer_id":    user.id,
        "filename":     image.filename,
        "content_type": image.content_type,
        "data":         data,
        "uploaded_at":  datetime.utcnow(),
    }
    mongo_id = None
    try:
        mongo_id = str(mongo["pest_images"].insert_one(img_doc).inserted_id)
    except Exception as exc:
        logger.warning("Pest image archive skipped: %s", exc)

    # 2. CNN prediction
    result = pesticide_model.predict(data)

    # 3. Compliance check
    compliance = compliance_engine.validate(result["pesticide"], "pesticide", db, user.id)
    final_pesticide  = result["pesticide"]
    original         = None
    substituted      = False

    if compliance["status"] in ("Restricted", "Banned") and compliance["alternative"]:
        original         = final_pesticide
        final_pesticide  = compliance["alternative"]
        compliance       = compliance_engine.validate(final_pesticide, "pesticide")
        substituted      = True

    # 4. Persist recommendation
    rec = Recommendation(
        farmer_id=user.id,
        rec_type="pesticide",
        substance_name=final_pesticide,
        confidence_score=result["confidence"],
        compliance_status=compliance["status"],
        regulatory_ref=compliance.get("reg_number"),
        pest_detected=result["pest_detected"],
        severity=result["severity"],
        image_mongo_id=mongo_id,
    )
    db.add(rec)
    db.commit()

    return PesticideRecommendation(
        pest_detected=result["pest_detected"],
        severity=result["severity"],
        confidence=result["confidence"],
        top_predictions=result["top_predictions"],
        pesticide=final_pesticide,
        dosage_note="Follow label instructions strictly. Wear full PPE (gloves, mask, goggles).",
        application_tip=result["application_tip"],
        compliance_status=compliance["status"],
        regulatory_ref=compliance.get("reg_number"),
        regulatory_body=compliance.get("regulatory_body"),
        substituted=substituted,
        original_recommendation=original,
    )


@router.get("/history")
def pesticide_history(
    limit: int    = 10,
    db:    Session = Depends(get_db),
    user:  User    = Depends(get_current_user),
):
    return (
        db.query(Recommendation)
        .filter(Recommendation.farmer_id == user.id, Recommendation.rec_type == "pesticide")
        .order_by(Recommendation.created_at.desc())
        .limit(limit)
        .all()
    )
