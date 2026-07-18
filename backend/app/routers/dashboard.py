from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import func
from app.database import get_db
from app.models.models import Recommendation, User
from app.schemas.schemas import DashboardStats, RecommendationHistory
from app.routers.auth import get_current_user

router = APIRouter()


@router.get("/stats", response_model=DashboardStats)
def get_stats(
    db:   Session = Depends(get_db),
    user: User    = Depends(get_current_user),
):
    recs = db.query(Recommendation).filter(Recommendation.farmer_id == user.id).all()
    total = len(recs)
    if total == 0:
        return DashboardStats(
            total_recommendations=0,
            avg_confidence=0.0,
            compliance_rate=0.0,
            hectares_covered=0.0,
        )
    avg_conf = sum(r.confidence_score for r in recs) / total
    approved = sum(1 for r in recs if r.compliance_status == "Approved")
    return DashboardStats(
        total_recommendations=total,
        avg_confidence=round(avg_conf * 100, 1),
        compliance_rate=round((approved / total) * 100, 1),
        hectares_covered=round(total * 0.35, 1),  # estimate
    )


@router.get("/history", response_model=list[RecommendationHistory])
def get_history(
    limit: int    = 20,
    skip:  int    = 0,
    db:    Session = Depends(get_db),
    user:  User    = Depends(get_current_user),
):
    return (
        db.query(Recommendation)
        .filter(Recommendation.farmer_id == user.id)
        .order_by(Recommendation.created_at.desc())
        .offset(skip)
        .limit(limit)
        .all()
    )
