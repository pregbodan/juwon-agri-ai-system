from pydantic import BaseModel, Field, EmailStr, validator
from typing import Optional
from enum import Enum
from datetime import datetime


# ── Auth ──────────────────────────────────────────────────────────────────────

class UserCreate(BaseModel):
    email: EmailStr
    full_name: str
    password: str = Field(..., min_length=8)


class UserOut(BaseModel):
    id: int
    email: EmailStr
    full_name: str
    role: str
    is_active: bool
    created_at: datetime

    class Config:
        from_attributes = True


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


class TokenData(BaseModel):
    user_id: Optional[int] = None


# ── Soil / Fertilizer ─────────────────────────────────────────────────────────

class CropType(str, Enum):
    maize   = "maize"
    rice    = "rice"
    cassava = "cassava"
    yam     = "yam"
    tomato  = "tomato"
    soybean = "soybean"
    wheat   = "wheat"
    millet  = "millet"


class SoilInput(BaseModel):
    ph:          float = Field(..., ge=4.0, le=9.0,   description="Soil pH (4–9)")
    nitrogen:    float = Field(..., ge=0,   le=500,   description="Nitrogen kg/ha")
    phosphorus:  float = Field(..., ge=0,   le=500,   description="Phosphorus kg/ha")
    potassium:   float = Field(..., ge=0,   le=500,   description="Potassium kg/ha")
    moisture:    float = Field(..., ge=0,   le=100,   description="Soil moisture %")
    temperature: float = Field(..., ge=-10, le=60,    description="Soil temp °C")
    crop_type:   CropType
    location_lat: Optional[float] = Field(None, ge=-90, le=90)
    location_lng: Optional[float] = Field(None, ge=-180, le=180)


class XAIFeature(BaseModel):
    feature: str
    importance: float


class FertilizerRecommendation(BaseModel):
    fertilizer_type:    str
    dosage_kg_per_ha:   float
    application_method: str
    schedule:           list[str]
    confidence_score:   float
    explanation:        str
    xai_features:       list[XAIFeature]
    compliance_status:  str
    regulatory_ref:     Optional[str]
    regulatory_body:    Optional[str]
    notes:              Optional[str]


# ── Pesticide ─────────────────────────────────────────────────────────────────

class PestPrediction(BaseModel):
    pest: str
    probability: float


class PesticideRecommendation(BaseModel):
    pest_detected:    str
    severity:         str
    confidence:       float
    top_predictions:  list[PestPrediction]
    pesticide:        str
    dosage_note:      str
    application_tip:  str
    compliance_status: str
    regulatory_ref:   Optional[str]
    regulatory_body:  Optional[str]
    substituted:      bool
    original_recommendation: Optional[str]


# ── Compliance ────────────────────────────────────────────────────────────────

class ComplianceCheck(BaseModel):
    substance:      str
    substance_type: str = "pesticide"


class ComplianceResult(BaseModel):
    status:          str
    substance:       str
    regulatory_body: Optional[str]
    reg_number:      Optional[str]
    valid_until:     Optional[str]
    reason:          Optional[str]
    alternative:     Optional[str]
    notes:           Optional[str]


# ── Dashboard ─────────────────────────────────────────────────────────────────

class RecommendationHistory(BaseModel):
    id:               int
    rec_type:         str
    substance_name:   str
    compliance_status: str
    confidence_score: float
    pest_detected:    Optional[str]
    severity:         Optional[str]
    created_at:       datetime

    class Config:
        from_attributes = True


class DashboardStats(BaseModel):
    total_recommendations: int
    avg_confidence:        float
    compliance_rate:       float
    hectares_covered:      float
