from sqlalchemy import Column, Integer, Float, String, DateTime, ForeignKey, Boolean, Text
from sqlalchemy.orm import relationship
from datetime import datetime
from app.database import Base


class User(Base):
    __tablename__ = "users"

    id            = Column(Integer, primary_key=True, index=True)
    email         = Column(String(255), unique=True, index=True, nullable=False)
    full_name     = Column(String(255))
    hashed_password = Column(String(255), nullable=False)
    is_active     = Column(Boolean, default=True)
    role          = Column(String(50), default="farmer")  # farmer | agronomist | admin
    created_at    = Column(DateTime, default=datetime.utcnow)

    soil_readings     = relationship("SoilReading", back_populates="farmer")
    recommendations   = relationship("Recommendation", back_populates="farmer")


class SoilReading(Base):
    __tablename__ = "soil_readings"

    id            = Column(Integer, primary_key=True, index=True)
    farmer_id     = Column(Integer, ForeignKey("users.id"))
    ph            = Column(Float, nullable=False)
    nitrogen      = Column(Float)
    phosphorus    = Column(Float)
    potassium     = Column(Float)
    moisture      = Column(Float)
    temperature   = Column(Float)
    crop_type     = Column(String(100))
    location_lat  = Column(Float)
    location_lng  = Column(Float)
    created_at    = Column(DateTime, default=datetime.utcnow)

    farmer        = relationship("User", back_populates="soil_readings")
    recommendations = relationship("Recommendation", back_populates="soil_reading")


class Recommendation(Base):
    __tablename__ = "recommendations"

    id                = Column(Integer, primary_key=True, index=True)
    farmer_id         = Column(Integer, ForeignKey("users.id"))
    soil_reading_id   = Column(Integer, ForeignKey("soil_readings.id"), nullable=True)
    rec_type          = Column(String(50))  # fertilizer | pesticide
    substance_name    = Column(String(255))
    dosage            = Column(Float, nullable=True)
    application_method = Column(String(255), nullable=True)
    confidence_score  = Column(Float)
    compliance_status = Column(String(50))
    regulatory_ref    = Column(String(255), nullable=True)
    explanation       = Column(Text, nullable=True)
    pest_detected     = Column(String(255), nullable=True)
    severity          = Column(String(50), nullable=True)
    image_mongo_id    = Column(String(255), nullable=True)
    created_at        = Column(DateTime, default=datetime.utcnow)

    farmer       = relationship("User", back_populates="recommendations")
    soil_reading = relationship("SoilReading", back_populates="recommendations")


class ViolationLog(Base):
    __tablename__ = "violation_logs"

    id            = Column(Integer, primary_key=True, index=True)
    farmer_id     = Column(Integer, ForeignKey("users.id"), nullable=True)
    substance     = Column(String(255))
    violation_type = Column(String(50))
    endpoint      = Column(String(255), nullable=True)
    created_at    = Column(DateTime, default=datetime.utcnow)
