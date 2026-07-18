from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.database import get_db
from app.schemas.schemas import ComplianceCheck, ComplianceResult
from app.services.compliance_engine import compliance_engine
from app.models.models import ViolationLog, User
from app.routers.auth import get_current_user

router = APIRouter()


@router.post("/check", response_model=ComplianceResult)
def check_substance(
    payload: ComplianceCheck,
    user:    User    = Depends(get_current_user),
    db:      Session = Depends(get_db),
):
    result = compliance_engine.validate(
        payload.substance, payload.substance_type, db, user.id
    )
    return ComplianceResult(**result)


@router.get("/violations")
def get_violations(
    limit: int    = 50,
    db:    Session = Depends(get_db),
    user:  User    = Depends(get_current_user),
):
    if user.role not in ("admin", "agronomist"):
        return {"message": "Access restricted to admin and agronomist roles."}
    return (
        db.query(ViolationLog)
        .order_by(ViolationLog.created_at.desc())
        .limit(limit)
        .all()
    )


@router.post("/reload-db")
def reload_regulatory_db(user: User = Depends(get_current_user)):
    if user.role != "admin":
        return {"message": "Admin only."}
    compliance_engine.reload()
    return {"message": "Regulatory database reloaded successfully."}
