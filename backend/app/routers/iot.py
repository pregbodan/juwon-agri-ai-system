import logging
from datetime import datetime, timedelta
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Header
from sqlalchemy.orm import Session
from sqlalchemy import func, desc, or_

from app.database import get_db, get_mongo
from app.models.iot_models import IoTDevice, SensorReading, AutoDetectionResult
from app.models.models import User
from app.schemas.iot_schemas import (
    SensorPayload, SensorReadingOut, DeviceRegister, DeviceOut,
    DeviceRegisterOut,
    LatestReadingOut, SensorStats, AutoDetectOut,
)
from app.ml.pesticide_model import pesticide_model
from app.services.compliance_engine import compliance_engine
from app.services.alert_service import evaluate_alerts, get_agronomic_advice
from app.routers.auth import get_current_user

logger = logging.getLogger(__name__)
router = APIRouter()

ALLOWED_IMAGE_TYPES = {"image/jpeg", "image/png", "image/webp"}
MAX_IMAGE_BYTES     = 10 * 1024 * 1024


def get_device_owner_id(device: IoTDevice) -> Optional[int]:
    return device.user_id or device.farmer_id


# ─── Device token validation (lightweight auth for ESP32) ─────────────────────
def validate_device(
    x_device_token: str = Header(..., alias="X-Device-Token"),
    x_device_id:    str = Header(..., alias="X-Device-ID"),
    db: Session = Depends(get_db),
) -> IoTDevice:
    device = db.query(IoTDevice).filter(
        IoTDevice.device_id    == x_device_id,
        IoTDevice.device_token == x_device_token,
        IoTDevice.is_active    == True,
    ).first()
    if not device:
        raise HTTPException(403, "Invalid device credentials")
    # Update last-seen timestamp
    device.last_seen = datetime.utcnow()
    db.commit()
    return device


# ═══════════════════════════════════════════════════════════════════════════════
# ESP32 endpoints (no user JWT — device token auth)
# ═══════════════════════════════════════════════════════════════════════════════

@router.post("/sensor-reading", status_code=201)
def ingest_sensor_reading(
    payload: SensorPayload,
    device:  IoTDevice = Depends(validate_device),
    db:      Session   = Depends(get_db),
):
    """Receive sensor data from ESP32 node."""
    alerts = evaluate_alerts(
        device.device_id,
        payload.temperature, payload.humidity,
        payload.soil_moisture, payload.lux, payload.ldr_digital,
    )

    reading = SensorReading(
        device_id       = device.device_id,
        farmer_id       = get_device_owner_id(device),
        field_id        = payload.field_id or device.field_id,
        temperature     = payload.temperature,
        humidity        = payload.humidity,
        soil_moisture   = payload.soil_moisture,
        lux             = payload.lux,
        raw_ldr_adc     = payload.raw_ldr_adc,
        raw_soil_adc    = payload.raw_soil_adc,
        ldr_digital     = payload.ldr_digital,
        light_condition = payload.light_condition,
        alert_drought   = alerts.drought,
        alert_heat      = alerts.heat,
        alert_frost     = alerts.frost,
        alert_dark      = alerts.dark,
    )
    db.add(reading)
    db.commit()

    logger.info(
        "[IoT] %s | T:%.1f°C H:%.1f%% M:%.1f%% Lux:%.0f | %d alert(s)",
        device.device_id, payload.temperature, payload.humidity,
        payload.soil_moisture, payload.lux, len(alerts.messages),
    )

    return {
        "status":       "ok",
        "reading_id":   reading.id,
        "alerts":       alerts.messages,
        "advice":       get_agronomic_advice(
            payload.temperature, payload.humidity,
            payload.soil_moisture, payload.lux
        ),
        "next_interval": 30,  # seconds — server can adjust dynamically
    }


@router.post("/auto-detect", status_code=201)
async def auto_detect_pest(
    image:       UploadFile = File(...),
    device:      IoTDevice  = Depends(validate_device),
    x_field_id:  Optional[int] = Header(None, alias="X-Field-ID"),
    x_context_device_id: Optional[str] = Header(None, alias="X-Context-Device-ID"),
    db:          Session    = Depends(get_db),
    mongo                   = Depends(get_mongo),
):
    """Receive a crop photo from ESP32, run pest detection, store result."""
    if image.content_type not in ALLOWED_IMAGE_TYPES:
        raise HTTPException(400, "Invalid image type")

    data = await image.read()
    if len(data) > MAX_IMAGE_BYTES:
        raise HTTPException(400, "Image too large (max 10 MB)")

    # Store raw image in MongoDB
    from datetime import datetime as dt
    mongo_id = str(mongo["auto_detect_images"].insert_one({
        "device_id":   device.device_id,
        "farmer_id":   get_device_owner_id(device),
        "data":        data,
        "uploaded_at": dt.utcnow(),
    }).inserted_id)

    # CNN prediction
    result     = pesticide_model.predict(data)
    compliance = compliance_engine.validate(result["pesticide"], "pesticide")

    final_pesticide = result["pesticide"]
    if compliance["status"] in ("Restricted", "Banned") and compliance["alternative"]:
        final_pesticide = compliance["alternative"]
        compliance      = compliance_engine.validate(final_pesticide, "pesticide")

    # Get the latest sensor reading for context.
    # By default we use the camera device itself, but a separate sensor hub can
    # be linked via X-Context-Device-ID.
    context_device_id = x_context_device_id or device.device_id
    context_device = db.query(IoTDevice).filter(
        IoTDevice.device_id == context_device_id,
        or_(
            IoTDevice.user_id == get_device_owner_id(device),
            IoTDevice.farmer_id == get_device_owner_id(device),
        ),
        IoTDevice.is_active == True,
    ).first()
    if not context_device:
        raise HTTPException(404, "Context device not found")

    latest = (
        db.query(SensorReading)
        .filter(SensorReading.device_id == context_device.device_id)
        .order_by(desc(SensorReading.created_at))
        .first()
    )

    rec = AutoDetectionResult(
        device_id            = device.device_id,
        farmer_id            = get_device_owner_id(device),
        field_id             = x_field_id if x_field_id is not None else (context_device.field_id or device.field_id),
        pest_detected        = result["pest_detected"],
        severity             = result["severity"],
        confidence           = result["confidence"],
        pesticide_rec        = final_pesticide,
        compliance_status    = compliance["status"],
        image_mongo_id       = mongo_id,
        temperature_at_cap   = latest.temperature if latest else None,
        soil_moisture_at_cap = latest.soil_moisture if latest else None,
    )
    db.add(rec)
    db.commit()

    logger.info(
        "[AUTO-DETECT] %s (ctx=%s) → %s (%.0f%%) → %s [%s]",
        device.device_id, context_device.device_id, result["pest_detected"],
        result["confidence"] * 100, final_pesticide, compliance["status"],
    )

    return {
        "status":          "ok",
        "pest_detected":   result["pest_detected"],
        "severity":        result["severity"],
        "confidence":      result["confidence"],
        "pesticide":       final_pesticide,
        "compliance":      compliance["status"],
    }


# ═══════════════════════════════════════════════════════════════════════════════
# Dashboard endpoints (JWT auth — for the Next.js frontend)
# ═══════════════════════════════════════════════════════════════════════════════

@router.post("/devices/register", response_model=DeviceRegisterOut, status_code=201)
def register_device(
    payload: DeviceRegister,
    token:   str     = None,   # optional pairing token
    db:      Session = Depends(get_db),
    user:    User    = Depends(get_current_user),
):
    """Register a new ESP32 node for this farmer account."""
    existing = db.query(IoTDevice).filter(IoTDevice.device_id == payload.device_id).first()
    if existing:
        raise HTTPException(400, "Device ID already registered")

    import secrets
    device_token = secrets.token_hex(32)

    device = IoTDevice(
        device_id    = payload.device_id,
        device_token = device_token,
        farmer_id    = user.id,
        user_id      = user.id,
        device_type  = payload.device_type,
        field_name   = payload.field_name,
        location_lat = payload.location_lat,
        location_lng = payload.location_lng,
    )
    db.add(device)
    db.commit()
    db.refresh(device)

    # Return token once — farmer copies it into ESP32 firmware config.h
    return {**DeviceOut.model_validate(device).model_dump(), "device_token": device_token}


@router.get("/devices", response_model=list[DeviceOut])
def list_devices(
    db:   Session = Depends(get_db),
    user: User    = Depends(get_current_user),
):
    return db.query(IoTDevice).filter(
        or_(
            IoTDevice.user_id == user.id,
            IoTDevice.farmer_id == user.id,
        )
    ).all()


@router.delete("/devices/{device_id}", status_code=204)
def delete_device(
    device_id: str,
    db:        Session = Depends(get_db),
    user:      User    = Depends(get_current_user),
):
    device = db.query(IoTDevice).filter(
        IoTDevice.device_id == device_id,
        or_(
            IoTDevice.user_id == user.id,
            IoTDevice.farmer_id == user.id,
        ),
    ).first()
    if not device:
        raise HTTPException(404, "Device not found")

    db.delete(device)
    db.commit()
    return None


@router.get("/latest", response_model=list[LatestReadingOut])
def latest_readings(
    db:   Session = Depends(get_db),
    user: User    = Depends(get_current_user),
):
    """
    Return the most recent sensor reading for each of the user's devices.
    Used by the live sensor dashboard.
    """
    devices = db.query(IoTDevice).filter(
        or_(
            IoTDevice.user_id == user.id,
            IoTDevice.farmer_id == user.id,
        ),
        IoTDevice.is_active == True,
    ).all()

    results = []
    for dev in devices:
        reading = (
            db.query(SensorReading)
            .filter(SensorReading.device_id == dev.device_id)
            .order_by(desc(SensorReading.created_at))
            .first()
        )
        if not reading:
            continue

        alerts = []
        if reading.alert_drought: alerts.append("Drought risk")
        if reading.alert_heat:    alerts.append("Heat stress")
        if reading.alert_frost:   alerts.append("Frost risk")
        if reading.alert_dark:    alerts.append("Low light")

        results.append(LatestReadingOut(
            device_id       = dev.device_id,
            field_name      = dev.field_name,
            temperature     = reading.temperature,
            humidity        = reading.humidity,
            soil_moisture   = reading.soil_moisture,
            lux             = reading.lux,
            light_condition = reading.light_condition,
            ldr_digital     = reading.ldr_digital,
            alerts          = alerts,
            last_seen       = reading.created_at,
        ))

    return results


@router.get("/readings/{device_id}", response_model=list[SensorReadingOut])
def device_readings(
    device_id: str,
    hours:     int = 24,
    limit:     int = 200,
    db:        Session = Depends(get_db),
    user:      User    = Depends(get_current_user),
):
    """Return historical readings for a device (for charting)."""
    device = db.query(IoTDevice).filter(
        IoTDevice.device_id == device_id,
        or_(
            IoTDevice.user_id == user.id,
            IoTDevice.farmer_id == user.id,
        ),
    ).first()
    if not device:
        raise HTTPException(404, "Device not found")

    since = datetime.utcnow() - timedelta(hours=hours)
    return (
        db.query(SensorReading)
        .filter(
            SensorReading.device_id  == device_id,
            SensorReading.created_at >= since,
        )
        .order_by(desc(SensorReading.created_at))
        .limit(limit)
        .all()
    )


@router.get("/stats/{device_id}", response_model=SensorStats)
def device_stats(
    device_id: str,
    hours:     int = 24,
    db:        Session = Depends(get_db),
    user:      User    = Depends(get_current_user),
):
    """Aggregated statistics for a device over a time window."""
    device = db.query(IoTDevice).filter(
        IoTDevice.device_id == device_id,
        or_(
            IoTDevice.user_id == user.id,
            IoTDevice.farmer_id == user.id,
        ),
    ).first()
    if not device:
        raise HTTPException(404, "Device not found")

    since = datetime.utcnow() - timedelta(hours=hours)
    agg = db.query(
        func.avg(SensorReading.temperature).label("avg_temp"),
        func.avg(SensorReading.humidity).label("avg_hum"),
        func.avg(SensorReading.soil_moisture).label("avg_soil"),
        func.avg(SensorReading.lux).label("avg_lux"),
        func.min(SensorReading.temperature).label("min_temp"),
        func.max(SensorReading.temperature).label("max_temp"),
        func.count(SensorReading.id).label("count"),
    ).filter(
        SensorReading.device_id  == device_id,
        SensorReading.created_at >= since,
    ).first()

    return SensorStats(
        avg_temperature   = round(agg.avg_temp  or 0, 1),
        avg_humidity      = round(agg.avg_hum   or 0, 1),
        avg_soil_moisture = round(agg.avg_soil  or 0, 1),
        avg_lux           = round(agg.avg_lux   or 0, 0),
        min_temperature   = round(agg.min_temp  or 0, 1),
        max_temperature   = round(agg.max_temp  or 0, 1),
        reading_count     = agg.count or 0,
        period_hours      = hours,
    )


@router.get("/auto-detections", response_model=list[AutoDetectOut])
def auto_detections(
    limit: int    = 20,
    db:    Session = Depends(get_db),
    user:  User    = Depends(get_current_user),
):
    """Auto pest detections from all of the user's devices."""
    device_ids = [
        d.device_id for d in
        db.query(IoTDevice.device_id).filter(
            or_(
                IoTDevice.user_id == user.id,
                IoTDevice.farmer_id == user.id,
            )
        ).all()
    ]
    return (
        db.query(AutoDetectionResult)
        .filter(AutoDetectionResult.device_id.in_(device_ids))
        .order_by(desc(AutoDetectionResult.created_at))
        .limit(limit)
        .all()
    )
