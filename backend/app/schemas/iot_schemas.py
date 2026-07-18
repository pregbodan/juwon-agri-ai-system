from pydantic import BaseModel, Field
from typing import Optional, Literal
from datetime import datetime


class SensorPayload(BaseModel):
    """Incoming payload from ESP32 node."""
    device_id:       str
    field_id:        Optional[int] = None
    temperature:     float = Field(..., ge=-40, le=80)
    humidity:        float = Field(..., ge=0, le=100)
    soil_moisture:   float = Field(..., ge=0, le=100)
    lux:             float = Field(..., ge=0)
    light_condition: str
    raw_soil_adc:    int
    raw_ldr_adc:     int
    ldr_digital:     bool


class SensorReadingOut(BaseModel):
    id:              int
    device_id:       str
    temperature:     float
    humidity:        float
    soil_moisture:   float
    lux:             float
    light_condition: str
    ldr_digital:     bool
    alert_drought:   bool
    alert_heat:      bool
    alert_frost:     bool
    alert_dark:      bool
    created_at:      datetime

    class Config:
        from_attributes = True


class DeviceRegister(BaseModel):
    device_id:   str
    field_name:  Optional[str] = None
    device_type: Literal["esp32_dev_board", "ai_thinker_esp32_cam", "esp32_s3"] = "esp32_dev_board"
    location_lat: Optional[float] = None
    location_lng: Optional[float] = None


class DeviceOut(BaseModel):
    id:          int
    device_id:   str
    field_name:  Optional[str]
    user_id:     Optional[int] = None
    device_type: str
    is_active:   bool
    last_seen:   Optional[datetime]
    created_at:  datetime

    class Config:
        from_attributes = True


class DeviceRegisterOut(DeviceOut):
    device_token: str


class AutoDetectOut(BaseModel):
    device_id:         str
    pest_detected:     str
    severity:          str
    confidence:        float
    pesticide_rec:     str
    compliance_status: str
    created_at:        datetime

    class Config:
        from_attributes = True


class LatestReadingOut(BaseModel):
    device_id:       str
    field_name:      Optional[str]
    temperature:     float
    humidity:        float
    soil_moisture:   float
    lux:             float
    light_condition: str
    ldr_digital:     bool
    alerts:          list[str]
    last_seen:       datetime


class SensorStats(BaseModel):
    avg_temperature:   float
    avg_humidity:      float
    avg_soil_moisture: float
    avg_lux:           float
    min_temperature:   float
    max_temperature:   float
    reading_count:     int
    period_hours:      int
