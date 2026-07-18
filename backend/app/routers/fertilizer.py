from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.database import get_db
from app.schemas.schemas import SoilInput, FertilizerRecommendation
from app.ml.fertilizer_model import fertilizer_model
from app.services.compliance_engine import compliance_engine
from app.models.models import SoilReading, Recommendation, User
from app.routers.auth import get_current_user

router = APIRouter()


@router.post("/recommend", response_model=FertilizerRecommendation)
def recommend_fertilizer(
    soil: SoilInput,
    db:   Session = Depends(get_db),
    user: User    = Depends(get_current_user),
):
    # 1. Persist soil reading
    reading = SoilReading(
        farmer_id=user.id, ph=soil.ph, nitrogen=soil.nitrogen,
        phosphorus=soil.phosphorus, potassium=soil.potassium,
        moisture=soil.moisture, temperature=soil.temperature,
        crop_type=soil.crop_type, location_lat=soil.location_lat,
        location_lng=soil.location_lng,
    )
    db.add(reading)
    db.commit()
    db.refresh(reading)

    # 2. AI prediction
    result = fertilizer_model.predict(soil.model_dump())

    # 3. Compliance validation
    compliance = compliance_engine.validate(
        result["fertilizer_type"], "fertilizer", db, user.id
    )
    final_name = result["fertilizer_type"]
    substituted = False

    if compliance["status"] in ("Restricted", "Banned") and compliance["alternative"]:
        final_name  = compliance["alternative"]
        compliance  = compliance_engine.validate(final_name, "fertilizer")
        substituted = True

    # 4. Persist recommendation
    rec = Recommendation(
        farmer_id=user.id, soil_reading_id=reading.id,
        rec_type="fertilizer", substance_name=final_name,
        dosage=result["dosage"], application_method="Broadcast / band application",
        confidence_score=result["confidence_score"],
        compliance_status=compliance["status"],
        regulatory_ref=compliance.get("reg_number"),
        explanation=result["explanation"],
    )
    db.add(rec)
    db.commit()

    return FertilizerRecommendation(
        fertilizer_type=final_name,
        dosage_kg_per_ha=result["dosage"],
        application_method="Broadcast incorporation or band placement",
        schedule=result["schedule"],
        confidence_score=result["confidence_score"],
        explanation=result["explanation"],
        xai_features=result["xai_features"],
        compliance_status=compliance["status"],
        regulatory_ref=compliance.get("reg_number"),
        regulatory_body=compliance.get("regulatory_body"),
        notes=compliance.get("notes"),
    )


@router.get("/history")
def fertilizer_history(
    limit: int    = 10,
    db:    Session = Depends(get_db),
    user:  User    = Depends(get_current_user),
):
    recs = (
        db.query(Recommendation)
        .filter(Recommendation.farmer_id == user.id, Recommendation.rec_type == "fertilizer")
        .order_by(Recommendation.created_at.desc())
        .limit(limit)
        .all()
    )
    return recs
