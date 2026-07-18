from sqlalchemy import (
    Column, Integer, Float, String, DateTime, Boolean, ForeignKey, Text
)
from datetime import datetime
from app.database import Base


class IoTDevice(Base):
    """Registered ESP32-CAM nodes."""
    __tablename__ = "iot_devices"

    id           = Column(Integer, primary_key=True, index=True)
    device_id    = Column(String(100), unique=True, index=True, nullable=False)
    device_token = Column(String(255), nullable=False)          # hashed in production
    farmer_id    = Column(Integer, ForeignKey("users.id"))
    user_id      = Column(Integer, ForeignKey("users.id"), nullable=True, index=True)
    device_type  = Column(String(50), nullable=False, default="esp32_dev_board")
    field_id     = Column(Integer, nullable=True)
    field_name   = Column(String(255), nullable=True)
    location_lat = Column(Float, nullable=True)
    location_lng = Column(Float, nullable=True)
    is_active    = Column(Boolean, default=True)
    last_seen    = Column(DateTime, nullable=True)
    firmware_ver = Column(String(50), nullable=True)
    created_at   = Column(DateTime, default=datetime.utcnow)


class SensorReading(Base):
    """Time-series sensor data from ESP32 nodes."""
    __tablename__ = "sensor_readings"

    id              = Column(Integer, primary_key=True, index=True)
    device_id       = Column(String(100), ForeignKey("iot_devices.device_id"), index=True)
    farmer_id       = Column(Integer, ForeignKey("users.id"), nullable=True)
    field_id        = Column(Integer, nullable=True)

    # DHT22
    temperature     = Column(Float)        # °C
    humidity        = Column(Float)        # %

    # Soil moisture
    soil_moisture   = Column(Float)        # % (calibrated)
    raw_soil_adc    = Column(Integer)      # raw 0–4095

    # LDR
    lux             = Column(Float)        # estimated lux
    raw_ldr_adc     = Column(Integer)      # raw 0–4095
    ldr_digital     = Column(Boolean)      # True = bright (light detected)
    light_condition = Column(String(50))   # "Full sunlight", "Overcast", etc.

    # Alert flags (set by server-side logic)
    alert_drought   = Column(Boolean, default=False)   # soil < 20%
    alert_heat      = Column(Boolean, default=False)   # temp > 38°C
    alert_frost     = Column(Boolean, default=False)   # temp < 5°C
    alert_dark      = Column(Boolean, default=False)   # extended low light

    created_at      = Column(DateTime, default=datetime.utcnow, index=True)


class AutoDetectionResult(Base):
    """Results of automatic pest detection from ESP32 camera photos."""
    __tablename__ = "auto_detection_results"

    id                   = Column(Integer, primary_key=True, index=True)
    device_id            = Column(String(100), ForeignKey("iot_devices.device_id"))
    farmer_id            = Column(Integer, ForeignKey("users.id"), nullable=True)
    field_id             = Column(Integer, nullable=True)

    pest_detected        = Column(String(255))
    severity             = Column(String(50))
    confidence           = Column(Float)
    pesticide_rec        = Column(String(255))
    compliance_status    = Column(String(50))
    image_mongo_id       = Column(String(255))   # ref to raw image in MongoDB

    # Context at time of capture
    temperature_at_cap   = Column(Float, nullable=True)
    soil_moisture_at_cap = Column(Float, nullable=True)

    created_at           = Column(DateTime, default=datetime.utcnow, index=True)
